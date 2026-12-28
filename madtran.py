#!/usr/bin/env python3
# -*- coding: utf-8 -*
#import Caribe # 需要 Python 有 sqlite3 模块且能安装 torch
import os
import sys
import json
import time
import random
import asyncio
import sqlite3
import requests
import googletrans
from filelock import ReadWriteLock
from pypinyin import pinyin, Style

class DatabaseError(Exception):
	pass

class LockReentranceError(Exception):
	pass

USE_PROXY = True
DEF_PROXY_TYPE = "socks5h"
DEF_PROXY_ADDR = "localhost"
DEF_PROXY_PORT = 1080

try:
	HTTP_PROXY = os.environ['HTTP_PROXY']
	del os.environ['HTTP_PROXY']
except KeyError:
	try:
		HTTP_PROXY = os.environ['http_proxy']
		del os.environ['http_proxy']
	except KeyError:
		HTTP_PROXY = f'{DEF_PROXY_TYPE}://{DEF_PROXY_ADDR}:{DEF_PROXY_PORT}'

try:
	HTTPS_PROXY = os.environ['HTTPS_PROXY']
	del os.environ['HTTPS_PROXY']
except KeyError:
	try:
		HTTPS_PROXY = os.environ['https_proxy']
		del os.environ['https_proxy']
	except KeyError:
		HTTPS_PROXY = HTTP_PROXY

try:
	PROXY_TYPE, PROXY_ADDR_PORT = HTTP_PROXY.split('://', 1)
	PROXY_ADDR, PROXY_PORT = PROXY_ADDR_PORT.split(':', 1)
	PROXY_PORT = int(PROXY_PORT)
except IndexError:
	if len(HTTP_PROXY) == 0:
		USE_PROXY = False
	else:
		print("Parse environ `HTTP_PROXY` failed.")

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'apikey.txt'), 'r', encoding='utf-8') as k:
	apikey = k.read()

def askai(question):
	headers = {
		"Authorization": f"Bearer {apikey}",
		"Content-Type": "application/json"
	}
	data = {
		"model": "deepseek-v4-flash",
		"messages": [{"role": "user", "content": question}],
		"thinking": {"type": "disabled"}
	}
	response = requests.post(
		"https://api.deepseek.com/v1/chat/completions",
		headers = headers,
		json = data,
		proxies=None
	)
	try:
		return response.json()['choices'][0]['message']['content']
	except KeyError:
		raise ValueError(str(response.json()))

punct_replace_rule = {
	'，': ',',
	'。': '.',
	'、': ',',
	'“': '"',
	'”': '"',
	'‘': "'",
	'’': "'",
	'【': '[',
	'】': ']'
}

full2half_d = dict((i + 0xFEE0, i) for i in range(0x21, 0x7F))
full2half_d[0x3000] = 0x20
for zhp, enp in punct_replace_rule.items():
	full2half_d[ord(zhp)] = ord(enp)
def full2half(f2h):
	return f2h.translate(full2half_d)

from dictfix import (
	also_checkers,
	unwant_checkers,
	relation_checkers,
	to_be_removed,
	to_be_removed_heading,
	to_remove_ending_punctuations,
	particle_checkers_starting,
	particle_checkers_ending,
	rule_for_using_pinyin,
	place_name_hints,
	mountain_name_hints,
	preservable_unwants,
	builtin_rules,
	exclusion_rules,
	builtin_dict,
	builtin_synonyms,
)

def makepath(filename):
	return os.path.join(os.path.dirname(os.path.realpath(__file__)), filename)

class MadtranDict:
	def __init__(self):
		self.url = "https://www.mdbg.net/chinese/export/cedict/cedict_1_0_ts_utf-8_mdbg.zip"
		self.zipfile = makepath("cedict_1_0_ts_utf-8_mdbg.zip")
		self.member = "cedict_ts.u8"
		self.srcfile = makepath("cedict.txt")
		self.dbfile = makepath("madtran.db")
		self.parser = makepath("cedict_parse.py")
		self.dictfix_file = makepath("dictfix.py")
		self.lock = ReadWriteLock(makepath("madtran.lock"))
		self.con = None
		self.cur = None
		self.maxkeylen = 0

	def update_database(self, force = False):
		with self.lock.write_lock():
			cedict_updated = False
			if force:
				os.remove(self.dbfile)
			if os.path.exists(self.zipfile) and time.time() - os.path.getmtime(self.zipfile) > 86400:
				print("正在更新字典。")
				if os.path.exists(self.zipfile):
					os.remove(self.zipfile)

			if not os.path.exists(self.zipfile):
				if USE_PROXY:
					proxies = {
						"http": HTTP_PROXY,
						"https": HTTPS_PROXY
					}
					resp = None
					try:
						resp = requests.get(self.url, proxies=proxies)
					except requests.exceptions.ConnectionError as ec:
						print("下载中英字典过程中发生代理连接失败，尝试无代理连接。")
				if resp is None:
					try:
						resp = requests.get(self.url)
					except:
						print("下载中英字典失败，HTTP连接失败。")
						exit()
				if 200 <= resp.status_code < 300:
					print("下载字典成功。")
					with open(self.zipfile, 'wb') as f:
						resp.raw.decode_content = True
						f.write(resp.content)
					if os.path.exists(self.srcfile):
						os.remove(self.srcfile)
				else:
					print(f"下载字典失败：{resp.status_code}：{resp.content}")
					exit()

			if not os.path.exists(self.srcfile):
				import zipfile
				if os.path.exists(self.member):
					os.remove(self.member)
				with zipfile.ZipFile(self.zipfile, 'r') as z:
					z.extract(self.member)
				os.rename(self.member, self.srcfile)
				cedict_updated = True

			dictfix_updated = False
			if os.path.exists(self.dictfix_file) and os.path.exists(self.dbfile) and os.path.getmtime(self.dictfix_file) > os.path.getmtime(self.dbfile):
				dictfix_updated = True

			db_missing = not os.path.exists(self.dbfile)

			if cedict_updated or dictfix_updated or db_missing:
				import subprocess
				print("正在解析CEDict")
				subprocess.run([sys.executable, self.parser, self.dbfile])

	def close(self):
		self.cur = None
		if self.con is not None:
			self.con.close()
			self.con = None

	def open(self):
		try:
			self.con = sqlite3.connect('file:' + self.dbfile.replace('\\', '/') + '?mode=ro', uri=True)
			self.cur = self.con.cursor()
			self.maxkeylen = self.cur.execute("SELECT value FROM metadata WHERE key='cedict_maxkeylen'").fetchall()[0][0]
		except Exception as e:
			self.close()
			os.remove(self.dbfile)
			raise DatabaseError(e)

	def get_entry(self, word):
		rows = self.cur.execute("SELECT pron, comment FROM entry WHERE word=? ORDER BY pron, seq", (word,)).fetchall()
		if len(rows) == 0:
			return None
		expl = {}
		for pron, comment in rows:
			if pron in expl:
				expl[pron].append(comment)
			else:
				expl[pron] = [comment]
		return expl

	def get_simplified(self, word):
		rows = self.cur.execute("SELECT sc FROM t2s WHERE tc=?", (word,)).fetchall()
		if len(rows) == 0:
			return None
		return {r[0] for r in rows}

	def is_first_char(self, ch):
		return self.cur.execute("SELECT 1 FROM firstchars WHERE chr=? LIMIT 1", (ch,)).fetchone() is not None

	def get_zipart(self, ch):
		rows = self.cur.execute("SELECT ids FROM zipart WHERE zi=? ORDER BY seq", (ch,)).fetchall()
		if len(rows) == 0:
			return None
		return [r[0] for r in rows]

if __name__ == '__main__':
	dictdb = MadtranDict()
	dictdb.update_database(False)

pruned = dict()
redirected = set()
removed_expl = dict()
redirect_chosen = set()

def show_verbose():
	global pruned, redirected, removed_expl, redirect_chosen
	def show_comment(comset, prompt, delim='，'):
		try:
			if len(comset):
				print(f"{prompt}{delim.join(sorted(list(comset)))}")
		except TypeError:
			pass
	pruned_s = set()
	for orig, wr_pr in pruned.items():
		wr, pr = wr_pr
		if orig not in removed_expl:
			if len(pr) == 0: pr = '<空>'
			pruned_s |= {f'{wr}：{orig} -> {pr}'}
	removed_expl = {f'{wr} -> {ex}' for ex, wr in removed_expl.items()}
	show_comment(removed_expl, "移除的字典释义：\n* ", '\n* ')
	show_comment(redirected, "转义查询：")
	show_comment(redirect_chosen, "采用的转义查询：")
	show_comment(pruned_s, "释义简化：\n* ", '\n* ')

def remove_parenthesis(comment, parenthesis="()"):
	left, right = parenthesis
	result = []
	depth = 0
	start = 0

	while True:
		lpos = comment.find(left, start)
		rpos = comment.find(right, start)

		if lpos < 0:
			pos = rpos
		elif rpos < 0:
			pos = lpos
		else:
			pos = min(lpos, rpos)

		if pos < 0:
			if depth == 0:
				result.append(comment[start:])
			break

		if depth == 0:
			result.append(comment[start:pos])

		if comment[pos] == left:
			depth += 1
		elif depth:
			depth -= 1
		else:
			result.clear()

		start = pos + 1

	return "".join(result).replace("  ", " ").strip()

def extract_quoteds(comment, quote = '"'):
	a = comment.split('"')
	return [a[i * 2 + 1] for i in range(len(a) // 2)]

def get_starting_nonascii(comment):
	for i in range(len(comment)):
		if ord(comment[i]) <= 127:
			return comment[:i]
	return comment

def lookup(word):
	scwords = dictdb.get_simplified(word)
	if scwords is None:
		scwords = [word]
	for word in scwords:
		expl = dictdb.get_entry(word)
		if expl is not None:
			return expl

def is_particle(comment):
	for checker in particle_checkers_starting:
		if checker in comment:
			return True
	for checker in particle_checkers_ending:
		if checker in comment:
			return True
	return False

def is_mountain(comment):
	for hint in mountain_name_hints:
		if comment.startswith(hint):
			return True
	return False

def is_use_pinyin(comment):
	for rule in rule_for_using_pinyin:
		if rule in comment:
			return True
	return False

def get_starting_namelike_words(comment):
	cut = comment.split(' ')
	ret = []
	for word in cut:
		if len(word) != 0 and word[0].isupper():
			ret += [word]
		else:
			break
	return " ".join(ret)

def is_unwanted(comment):
	for checker in unwant_checkers:
		if checker in comment:
			return True
	return False

def is_unrelated(text, comment):
	for chkey, chcom in relation_checkers:
		if chkey not in text and chcom in comment:
			return True
	return False

def is_exclusion(text, comment):
	try:
		if comment in exclusion_rules[text]:
			return True
	except KeyError:
		pass
	return False

def get_seealso(comment):
	alsos = set()
	also = None
	for variant in also_checkers:
		if variant in comment:
			try:
				also = comment.split(variant, 1)[1].split('[', 1)[0].split('|')
				# 找到了一种语法表达的“另见”
				break
			except IndexError:
				pass

	if also is None:
		return set()

	# 找到“另见”后，把繁中的部分翻译为简中，并返回。
	for word in also:
		scs = dictdb.get_simplified(word)
		if scs is not None:
			alsos |= scs
		elif dictdb.get_entry(word) is not None:
			alsos |= {word}
	return alsos

def prune_place_name(comment):
	if len(comment) == 0 or comment[0].isupper() == False:
		return comment
	words = comment.split(' ')
	ret = []
	for word in words:
		ret += [word]
		if word in place_name_hints:
			break
	return " ".join(ret)

checked_options = set()

def get_best_random_expl(word, **kwargs):
	global redirected, redirect_chosen
	def check_bool_kwargs(keyword):
		global checked_options
		checked_options |= {keyword}
		try:
			return bool(kwargs[keyword])
		except KeyError:
			return False

	scwords = {word}
	scs = dictdb.get_simplified(word)
	if scs is not None:
		scwords |= scs
	expl = lookup(word)
	if expl is None:
		return word, False
	wpy = " ".join([p[0] for p in pinyin(word, style=Style.TONE3, neutral_tone_with_five=True)])
	wpyn = ''.join(c for c in wpy if c.isalpha())

	# 遍历查阅到的字典项，为进行大小写不敏感的拼音查找而复制出全大写的拼音项。
	upperlook = {}
	for pron, comments in expl.items():
		upron = pron.upper()
		if upron not in expl: upperlook[upron] = comments
	expl = {**expl, **upperlook}

	# 先找到所有相关的候选词
	cand = set()
	seealsos = set()
	cand_from = {}
	raw_comments = {}

	# 先找拼音对应的，找不到就不管拼音了
	def try_match_pinyin(expl):
		try:
			comments = expl[wpy]
		except KeyError:
			# 找不到拼音对应，则进行拼音不匹配的方式查询
			comments = []
			for pron, comm in expl.items():
				comments.extend(comm)
		return comments

	# 删除释义中不需要的字符串内容
	def get_pruned_comment(comment):
		nonlocal raw_comments
		try:
			before_prune = raw_comments[comment]
		except KeyError:
			before_prune = comment

		# 去掉括弧里的内容
		comment = remove_parenthesis(comment, "()")
		comment = remove_parenthesis(comment, "{}")

		# 去掉逗号
		comment = comment.replace(',', ' ')

		# 去掉多余的空格
		comment = comment.replace('  ', ' ')

		# 根据规则进行简化
		for wr in to_be_removed:
			comment = comment.replace(wr, '')
		comment = comment.replace('  ', ' ')
		for wr in to_be_removed_heading:
			if comment.startswith(wr):
				comment = comment.split(wr, 1)[1]
				break

		# 如果是地名，去掉不需要的部分
		comment = prune_place_name(comment)

		# 检测是否为山峰名字
		if is_mountain(comment):
			comment = get_starting_namelike_words(comment)
		if before_prune != comment:
			global pruned
			pruned[before_prune] = (word, comment)
		return comment

	# 检查内容是不是需要的
	# 如果是需要的，就会调用 `add_to_cand()` 将释义加入候选项
	# 如果不是，则直接返回。
	def check_comment(cw, comment):
		nonlocal seealsos, raw_comments
		global redirected, removed_expl

		# 此处统计“已移除项”，在去掉括弧内容和逗号内容后，把释义先添加到“已移除项”里，在最后没有被排除的时候再排除。
		remo = comment

		# 对“非另见”的释义移除进行提示。
		if cw == word: removed_expl[remo] = cw

		def add_to_cand(cmnt):
			nonlocal cand, cand_from
			global removed_expl
			# 筛选需要的
			cand |= {cmnt}
			cand_from[cmnt] = cw # 反向查询
			if remo in removed_expl:
				del removed_expl[remo] # 实际上没有被移除时，从“已移除项”里排除。

		if check_bool_kwargs('no-pinyin') == False:
			if is_use_pinyin(comment):
				raw_comments[wpyn] = comment
				if not is_exclusion(cw, wpyn):
					add_to_cand(wpyn)
				return

		# 提取引号里的内容
		quoteds = extract_quoteds(comment)

		# 记录原始释义
		before_prune = comment

		# 如果整个释义里、不要的东西都删除后就莫得释义内容了，则从引号里的内容里寻找可能有用的内容。
		if len(comment) == 0:
			for quoted in quoteds:
				check_comment(cw, quoted)
			return
		else:
			raw_comments[comment] = before_prune

		comment = get_pruned_comment(before_prune)

		# 去掉“particle”类型的解释，即语素描述
		if is_particle(comment):
			return

		# 去掉“另见”，但是要记录另见什么。
		seealso = get_seealso(comment)
		if len(seealso):
			seealsos |= seealso
			if remo in removed_expl:
				del removed_expl[remo]
			return

		# 去掉关联性匹配失败的内容
		if is_unrelated(cw, comment):
			return

		# 去掉需要被排除的释义
		if is_exclusion(cw, comment) or is_exclusion(cw, before_prune):
			return

		# 去掉其余不想要的内容
		if is_unwanted(comment):
			return

		# 添加至候选项
		add_to_cand(comment)

	# 找到后，处理每一个解释项，删掉不要的解释项，并记录“另见”
	for comment in try_match_pinyin(expl):
		check_comment(word, comment)

	# 如果没有符合条件的选项，则看看有没有合适的“另见”
	# 先把“另见”里面与当前词相同的去除
	while len(cand) == 0:
		no_seealsos = False
		while len(cand) == 0:
			# 去掉自己对自己的引用
			seealsos -= scwords
			if len(seealsos) == 0:
				no_seealsos = True
				break
			iter_seealsos = set(seealsos)
			seealsos = set()
			for also in iter_seealsos:
				alsoexpl = lookup(also)
				if alsoexpl is None:
					print(f"无法查询的“另见”条目：{also}")
					continue
				redirected |= {f"{word} -> {also}"}
				for comment in try_match_pinyin(alsoexpl):
					check_comment(also, comment)
		if no_seealsos:
			break

	cand = {s for s in cand if s.strip()}
	preservable_unwant_cands = set()
	for checker in preservable_unwants:
		for s in cand:
			if s.startswith(checker):
				preservable_unwant_cands |= {s}
	if len(cand) > len(preservable_unwant_cands):
		cand -= preservable_unwant_cands

	# 如果相关词里也给不出候选项，但是这个字其实在字典里，只是释义都被去除了，则返回空串
	if len(cand) == 0:
		return "", True

	# 准备从候选项里挑选内容
	if check_bool_kwargs('shortest'):
		# 挑选最短候选项
		chcom = sorted(cand, key=len)[0]
	elif check_bool_kwargs('longest'):
		# 挑选最长候选项
		chcom = sorted(cand, key=len)[-1]
	else:
		# 瞎几把挑选
		chcom = random.choice(list(cand))

	# 如果发生转义查询，则找回这个释义对应的辞头
	try:
		chword = cand_from[chcom]
		if word != chword:
			redirect_chosen |= {f"{word} -> {chword}"}
			word = chword
	except KeyError:
		pass

	return chcom, True

def merge_translation_result(trans):
	texbuf, tranbuf = '', ''
	prev_is_translated = True
	result = []
	for text, tran in trans:
		if text == tran:
			texbuf += text
			tranbuf += tran
			prev_is_translated = False
		else:
			if not prev_is_translated:
				result += [(texbuf, tranbuf)]
				texbuf, tranbuf = '', ''
				prev_is_translated = True
			result += [(text, tran)]
	if not prev_is_translated:
		result += [(texbuf, tranbuf)]
	return result

def replace_iteration_mark(text: str) -> str:
    """
    将“々”替换为它前面的非 ASCII 字符。
    规则：
    - 如果“々”是第一个字符，保留；
    - 如果“々”前一个字符是 ASCII 字符，保留；
    - 否则替换为前一个字符（按已处理结果判断，便于处理连续“々”）。
    """
    result = []
    mark = "々"
    for ch in text:
        if ch == mark:
            # 第一个字符，或前一个字符是 ASCII，则保留“々”
            if not result or ord(result[-1]) < 128:
                result.append(ch)
            else:
                # 前一个字符不是 ASCII，替换为前一个字符
                result.append(result[-1])
        else:
            result.append(ch)
    return "".join(result)

def madtran(text, **kwargs):
	global dictdb
	global checked_options
	checked_options |= {'custom-rules'}
	try:
		custom_rules = kwargs['custom-rules']
	except KeyError:
		custom_rules = {}
	fccr = {w[0] for w in custom_rules.keys()}
	rules = custom_rules
	crw_sorted = sorted(rules.keys(), key=len, reverse=True)
	def check_bool_kwargs(keyword):
		global checked_options
		checked_options |= {keyword}
		try:
			return bool(kwargs[keyword])
		except KeyError:
			return False
	dismantle_history = dict()
	def do_dismantle(ch, show_unknown = False):
		nonlocal dismantle_history
		if ch in dismantle_history:
			return dismantle_history[ch]
		ziparts = dictdb.get_zipart(ch)
		if ziparts is None:
			return ch
		dismantle = random.choice(ziparts)
		dismantle = remove_parenthesis(dismantle, '()')
		dismantle = remove_parenthesis(dismantle, '{}')
		dismantle = dismantle.replace('#', '')
		dismantle = dismantle.strip()
		if len(dismantle) == 0:
			ret = ch
			if show_unknown:
				print(f'遇到不认识的汉字「{ch}」。')
		else:
			ret = dismantle
			if show_unknown:
				print(f'遇到不认识的汉字「{ch}」，拆成偏旁部首「{dismantle}」')
		dismantle_history[ch] = ret
		return ret

	dictdb = MadtranDict()
	retry = 3
	db_is_good = True
	while retry:
		if not db_is_good:
			dictdb.update_database()
			db_is_good = True
		with dictdb.lock.read_lock():
			try:
				dictdb.open()
			except DatabaseError as e:
				db_is_good = False
				retry -= 1
				if retry != 0:
					continue
				else:
					raise e
			# 根据可能的词语长度，截取输入的句子来查字典找释义。
			if check_bool_kwargs("by-char"):
				search_range = range(dictdb.maxkeylen + 1)
			else:
				search_range = [8, 7, 6, 5, 4, 3, 2, 1]
				search_range += list(range(max(search_range) + 1, dictdb.maxkeylen + 1))
			trans = []
			text = text.replace('\n', ' ')
			# 如果用户要求拆字，则先拆字再翻译
			if check_bool_kwargs("dismantle"):
				dismantled = ""
				while len(text):
					dismantled += do_dismantle(text[0])
					text = text[1:]
				text = dismantled
			otxt = text
			if '々' in text:
				text = replace_iteration_mark(text)
			while len(text):
				# 过滤标点符号等字典里没有的东西
				if not dictdb.is_first_char(text[0]) and text[0] not in fccr:
					if dictdb.get_zipart(text[0]) is None:
						# 英文或者标点符号等，直接略过
						word = text[0]
						owrd = otxt[0]
						trans += [(owrd, full2half(word))]
						text = text[1:]
						otxt = otxt[1:]
						continue
					else:
						# 丈育发生——字典里没有这个字，但是 IDS 数据库里有，那就拆字！
						unknown = text[0]
						onknown = otxt[0]
						dismantle = do_dismantle(unknown, True)
						if dismantle == unknown:
							trans += [(onknown, full2half(unknown))]
							text = text[1:]
							otxt = otxt[1:]
						else:
							text = dismantle + text[1:]
							otxt = dismantle + otxt[1:]
						continue
				# 先从自定义规则里开始查
				crw_hit = False
				for crw in crw_sorted:
					if text.startswith(crw):
						lcrw = len(crw)
						trans += [(crw, rules[crw])]
						text = text[lcrw:]
						otxt = otxt[lcrw:]
						crw_hit = True
						break
				if crw_hit: continue
				# 进行遍历查词，根据 `search_range` 提供的搜索长度进行查词
				for wl in search_range:
					word = text[:wl]
					owrd = otxt[:wl]
					if word in builtin_synonyms:
						word = builtin_synonyms[word]
					tran, status = get_best_random_expl(word, **kwargs)
					if status:
						if len(tran) == 0 and wl > 1:
							# 如果没有翻译内容，但是词的长度不止一个汉字，则继续拆查
							pass
						else:
							trans += [(owrd, tran)]
							text = text[wl:]
							otxt = otxt[wl:]
							status = True
							break
				# 没查到，则直接把单字作为结果（跳过这个字）。
				if status == False:
					word = text[0]
					owrd = otxt[0]
					trans += [(owrd, full2half(word))]
					text = text[1:]
					otxt = otxt[1:]
					continue
			dictdb.close()
			break
	# 翻译出结果后，除最后一个单词，其余的单词的释义里的一些句尾符号要去除
	for i in range(len(trans) - 1):
		text, tran = trans[i]
		if full2half(text) == tran: continue
		# 如果原单词里不包含标点，那么应当去除翻译后的单词里的标点
		if len(set(text) & to_remove_ending_punctuations) == 0:
			for punctuation in to_remove_ending_punctuations:
				tran = tran.replace(punctuation, ' ')
			trans[i] = (text, tran.strip())
	return merge_translation_result(trans)

def get_result_string(trans):
	def remove_double_spaces(text):
		while "  " in text:
			text = text.replace("  ", " ")
		return text
	def punctuation_spacing(text, punctuation = ','):
		return text.replace(' ' + punctuation, punctuation).replace(punctuation + ' ', punctuation).replace(punctuation, punctuation + ' ').strip()
	result = ""
	for word, tran in trans:
		if word == tran:
			result += word
		else:
			if len(tran):
				if tran[0] in ['~', '-']:
					result = result.strip() + tran[1:].strip() + " "
				else:
					result += " " + tran + " "
	result = remove_double_spaces(result.strip())
	result = punctuation_spacing(result, ',')
	result = punctuation_spacing(result, '.')
	result = punctuation_spacing(result, '!')
	result = punctuation_spacing(result, '?')
	if len(result):
		if result[-1].isalpha():
			result += '.'
		start_pos = 0
		while True:
			hyphen_pos = result.find('-', start_pos)
			if hyphen_pos < 0 or hyphen_pos == len(result) - 1:
				break
			start_pos = hyphen_pos + 1
			if hyphen_pos > 0 and result[hyphen_pos - 1].isspace() == False and result[hyphen_pos + 1].isspace() == True:
				result = result[:hyphen_pos] + result[hyphen_pos + 2:]
	return result

class redirect_std_streams(object):
	def __init__(self, stdout=None, stderr=None):
		self._stdout = stdout or sys.stdout
		self._stderr = stderr or sys.stderr

	def __enter__(self):
		self.old_stdout, self.old_stderr = sys.stdout, sys.stderr
		self.old_stdout.flush(); self.old_stderr.flush()
		sys.stdout, sys.stderr = self._stdout, self._stderr
		os.environ['HTTP_PROXY'] = HTTP_PROXY
		os.environ['HTTPS_PROXY'] = HTTPS_PROXY

	def __exit__(self, exc_type, exc_value, traceback):
		self._stdout.flush(); self._stderr.flush()
		sys.stdout = self.old_stdout
		sys.stderr = self.old_stderr
		del os.environ['HTTP_PROXY']
		del os.environ['HTTPS_PROXY']

if __name__ == '__main__':

	def usage():
		print("用法：madtran [--shortest|--longest] [--no-ai] [--no-pinyin] [--verbose] [--by-char] [--dismantle] [--only-result] [--only-ai-result] [--only-result-tb] [--only-ai-result-tb] [--custom-rules=a:b,c:d] <中文内容>")
		print("参数：")
		print("  --help：显示此帮助")
		print("  --shortest：选用最短候选词")
		print("  --longest：选用最长候选词")
		print("  --dismantle：强制对每个输入的汉字进行莽夫式拆解")
		print("  --no-ai：不进行AI修正")
		print("  --no-pinyin：不进行拼音语素检查")
		print("  --verbose：显示查询的具体过程")
		print("  --by-char：进行逐字查词")
		print("  --only-result：仅输出结果句子")
		print("  --only-result-tb：仅输出结果句子被谷歌翻译回的中文句子")
		print("  --only-ai-result：仅输出 AI 纠正后的结果句子")
		print("  --only-ai-result-tb：仅输出 AI 纠正后的结果句子被谷歌翻译回的中文句子")
		print("  --custom-rules：指定自定义规则，特定单词按自定义规则进行翻译。规则内容格式例：蟹:rust,答辩:fecet")
		print("使用`CEDict`中英字典，对中文内容进行一个查字典式的翻译，然后使用AI语法纠正器纠正语法，进行一个莽夫式强行翻译。")
		print("莽夫式翻译可以模拟一个不会中文的人（手上却有中英字典）通过查字典进行逐词翻译，然后瞎几把选择释义（因为看不懂）造句。")
		print("造句后，句子很可能是语法不对的，于是使用现代赛博科技人工智能英语语法纠正器对句子的语法进行一个纠正。")
		print("纠正后，自动使用谷歌翻译再给翻译回中文，以对比翻译效果。")
		exit()

	text = ""
	options = {}
	for argi in range(1, len(sys.argv)):
		arg = sys.argv[argi]
		if arg.startswith('--'):
			akv = arg[2:].split('=', 1)
			if len(akv) < 2: akv += ['True']
			ak, av = akv
			options[ak] = av
		else:
			text = " ".join(sys.argv[argi:])
			break
	def check_bool_options(keyword):
		global checked_options
		checked_options |= {keyword}
		try:
			return bool(options[keyword])
		except KeyError:
			return False
	def check_any_bool_options(*keywords):
		for usages in keywords:
			if check_bool_options(usages):
				return True
		return False

	if len(text) == 0 or check_bool_options('help'):
		usage()

	wrongly_usages = []
	def check_arg_conflict(*conflist_args):
		global wrongly_usages
		confliction = set()
		for arg in conflist_args:
			if check_bool_options(arg):
				confliction |= {arg}
		if len(confliction) > 1:
			wrongly_usages += [confliction]

	check_arg_conflict('verbose', 'only-result', 'only-result-tb', 'only-ai-result', 'only-ai-result-tb')
	check_arg_conflict('no-ai', 'only-ai-result', 'only-ai-result-tb')
	if len(wrongly_usages):
		for confliction in wrongly_usages:
			print(f'--{"、--".join(confliction)} 用法冲突。')
		exit()

	if 'custom-rules' in options:
		try:
			options['custom-rules'] = { w.strip(): c.strip() for w, c in [rule.split(':', 1) for rule in options['custom-rules'].split(',')]}
		except:
			print('解析自定义翻译规则失败。自定义翻译规则的格式应当是每条规则使用冒号分隔单词和释义，并用逗号分隔多条规则。如果需要插入空格则需要使用双引号把整个命令行参数（包括`--custom-rules=`在内）包起来。')
			exit()

	clean_output = check_any_bool_options('only-result', 'only-result-tb', 'only-ai-result', 'only-ai-result-tb')
	if not clean_output:
		print("正在进行莽夫式翻译。")

	# 我们的按词翻译方案
	trans = madtran(text, **options)
	tranwords = "|".join(["空格" if "".join(kv) == '  ' else kv[0] if kv[1] == "" else "%s -> %s" % kv for kv in trans])
	result_string = get_result_string(trans)

	if check_bool_options("only-result"):
		print(result_string)
		exit()

	# 检查是否有输出，有输出才使用谷歌翻译
	if len(result_string) == 0:
		if not clean_output:
			print(f"原文：{text}")
			print("原始结果：<空>")
			if check_bool_options('verbose'):
				show_verbose()
		exit()

	if USE_PROXY:
		proxy = f'http://{PROXY_ADDR}:{PROXY_PORT}'
	else:
		proxy = None

	async def async_translated(text):
		async with googletrans.Translator(proxy=proxy) as translator:
			result = await translator.translate(text, dest='zh-cn')
			return result.text

	def get_translated(text):
		try:
			translated = asyncio.run(async_translated(text))
			transeng = '谷歌翻译'
		except Exception as e:
			print(f'谷歌翻译出现错误：{e}')
			translated = text
		if translated == text:
			try:
				translated = askai(f'请将以下英文翻译成中文，仅输出翻译后的内容，禁止进行任何提问。\n\n{text}')
				transeng = 'AI翻译'
			except:
				translated = '调用谷歌翻译和AI翻译均失败。'
				transeng = ''
		return translated, transeng

	def get_corrected(text):
		retry = 0
		why_retry = None
		while retry < 3:
			try:
				with redirect_std_streams(stdout=sys.stderr):
					#return Caribe.caribe_corrector(text)
					return askai(f'纠正以下英文句子的语法错误。无论如何也要纠正，纠正后的句子长度不应该超出原始句子的 1.5 倍。仅输出纠正后的句子。对于语义不通的部分可以进行改写。即使句子里只有一个英文单词，这个句子也是需要你处理的句子。禁止进行任何提问，也禁止因为无法翻译而输出无法翻译的理由，只能输出经过你处理的句子。\n\n{text}')
			except Exception as e:
				if why_retry is None: why_retry = str(e)
				retry += 1
		return f'AI 自动纠正失败：{why_retry}'

	translated_nc, transeng_nc = get_translated(result_string)
	if check_bool_options("only-result-tb"):
		print(translated_nc)
		exit()

	if not clean_output:
		print("已完成莽夫式翻译。")
		print(f"原文：{text}")
		if check_bool_options('verbose'):
			show_verbose()
		print(f"莽夫式翻译结果：\n{tranwords}")

	if check_bool_options('no-ai') == False:
		if not clean_output:
			print("AI语法纠正：")
			print(f"纠正前：{result_string}")
			if len(transeng_nc):
				if translated_nc == text or translated_nc == f'{text}。':
					print(f'{transeng_nc}的结果和原文一致。')
				else:
					print(f'{transeng_nc}：{translated_nc}')
			else:
				print(translated_nc)
			print("正在对生成的英文句子进行 AI 纠正。")

		corrected = get_corrected(result_string)
		if check_bool_options("only-ai-result"):
			print(corrected)
			exit()
		translated_co, transeng_co = get_translated(corrected)
		if check_bool_options("only-ai-result-tb"):
			print(translated_co)
			exit()
		if result_string.lower() != corrected.lower() and translated_nc != translated_co:
			print(f"纠正后：{corrected}")
			if len(transeng_co):
				if translated_co == text or translated_co == f'{text}。':
					print(f'{transeng_co}的结果和原文一致。')
				elif translated_co == translated_nc:
					print(f'{transeng_co}的结果和纠正前翻译的结果一致。')
				else:
					print(f'{transeng_co}：{translated_co}')
			else:
				print(translated_co)
		else:
			print("纠正后结果与纠正前一致。")
	else:
		print(f"生成句子：{result_string}")
		if len(transeng_nc):
			if translated_nc == text or translated_nc == f'{text}。':
				print(f'{transeng_nc}的结果和原文一致。')
			else:
				print(f'{transeng_nc}：{translated_nc}')
		else:
			print(translated_nc)

	unchecked_options = set(options.keys()) - checked_options
	if len(unchecked_options):
		print("未知选项：--" + "，--".join(unchecked_options))
