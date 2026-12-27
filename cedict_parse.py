#!/usr/bin/env python3
# -*- coding: utf-8 -*
import os
import sys
import json
import sqlite3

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

def load_zipart():
	zi_parts = {}
	with open(os.path.join("ids_db", "ids_lv2.txt"), "r", encoding="utf-8") as fr:
		for line in fr:
			line = line.strip()
			if line[0] == '#': continue
			zi, ids = line.split('\t', 1)
			ids = ids.replace(';', '\t')
			ids = ids.replace('⿰', '')
			ids = ids.replace('⿱', '')
			ids = ids.replace('⿲', '')
			ids = ids.replace('⿳', '')
			ids = ids.replace('⿴', '')
			ids = ids.replace('⿵', '')
			ids = ids.replace('⿶', '')
			ids = ids.replace('⿷', '')
			ids = ids.replace('⿼', '')
			ids = ids.replace('⿸', '')
			ids = ids.replace('⿹', '')
			ids = ids.replace('⿺', '')
			ids = ids.replace('⿽', '')
			ids = ids.replace('⿻', '')
			ids = ids.replace('⿿', '')
			ids = ids.replace('⿾', '')
			ids = ids.split('\t')
			try:
				zi_parts[zi] += ids
			except KeyError:
				zi_parts[zi] = ids
	return zi_parts

if __name__ == '__main__':
	os.chdir(os.path.dirname(os.path.realpath(__file__)))
	ctdict = {}
	cedict = {}
	tedict = {}
	firstchars = set()
	cedict_maxkeylen = 1
	tedict_maxkeylen = 1
	with open("cedict.txt", "r", encoding="utf-8") as fr:
		for line in fr:
			line = line.strip()
			if line[0] == '#': continue
			cut = line.split(' ', 2)
			tc = cut[0]
			sc = cut[1]
			cut = cut[2].split(']', 1)
			pron = cut[0].strip()
			expl = cut[1].strip()
			if pron[0] != '[':
				print("奇怪的发音格式：%s：%s]" % (sc, pron))
			else:
				pron = pron[1:]

			# 将拼音一律转换为小写，然后去除人名里面的中点
			pron = pron.lower().replace('·', '').replace('u:', 'v').replace('  ', ' ').strip()

			if len(expl) >= 2 and ("%s%s" % (expl[0], expl[-1])) == '//':
				expl = expl[1:-1].replace(';', '/').split('/')
			else:
				print("奇怪的解释格式：%s：%s" % (sc, expl))
				expl = [expl]
			expl = [ e.strip() for e in expl ]

			if sc != tc:
				try:
					ctdict[tc] |= {sc}
				except KeyError:
					ctdict[tc] = {sc}
				firstchars |= {tc[0]}

			try:
				scdata = cedict[sc]
			except KeyError:
				scdata = {}
			try:
				prondata = scdata[pron]
			except KeyError:
				prondata = []
			prondata.extend(expl)
			scdata[pron] = prondata
			cedict[sc] = scdata

			try:
				tcdata = tedict[tc]
			except KeyError:
				tcdata = {}
			try:
				prondata = tcdata[pron]
			except KeyError:
				prondata = []
			prondata.extend(expl)
			tcdata[pron] = prondata
			tedict[tc] = tcdata

			firstchars |= {sc[0]}
			cedict_maxkeylen = max(cedict_maxkeylen, len(sc))
			tedict_maxkeylen = max(tedict_maxkeylen, len(tc))

		for word, builtin_pron_comments in builtin_dict.items():
			cedict_maxkeylen = max(cedict_maxkeylen, len(word))
			if word in cedict:
				existing_pron_comments = cedict[word]
				for builtin_pron, builtin_comments in builtin_pron_comments.items():
					if builtin_pron in existing_pron_comments:
						existing_pron_comments[builtin_pron] += builtin_comments
					else:
						existing_pron_comments[builtin_pron] = builtin_comments
				cedict[word] = existing_pron_comments
			else:
				cedict[word] = builtin_pron_comments

		for word, builtin_pron_comments in builtin_rules.items():
			cedict_maxkeylen = max(cedict_maxkeylen, len(word))
			if word in cedict:
				existing_pron_comments = cedict[word]
				for builtin_pron, builtin_comments in builtin_pron_comments.items():
					existing_pron_comments[builtin_pron] = builtin_comments # replacement
				cedict[word] = existing_pron_comments
			else:
				cedict[word] = builtin_pron_comments

	with open("cedict.json", "w", encoding="utf-8") as fw:
		json.dump(cedict, fw, indent=4, ensure_ascii=False)

	with open("tedict.json", "w", encoding="utf-8") as fw:
		json.dump(tedict, fw, indent=4, ensure_ascii=False)

	dbfile = sys.argv[1] if len(sys.argv) > 1 else "madtran.db"
	if os.path.exists(dbfile):
		os.remove(dbfile)
	con = sqlite3.connect(dbfile)
	cur = con.cursor()
	cur.execute("PRAGMA journal_mode=OFF")
	cur.execute("PRAGMA synchronous=OFF")
	cur.execute("CREATE TABLE entry(word TEXT NOT NULL, pron TEXT NOT NULL COLLATE NOCASE, seq INT NOT NULL, comment TEXT NOT NULL, source TEXT NOT NULL DEFAULT 'cedict', PRIMARY KEY(word, pron, seq)) WITHOUT ROWID")
	cur.execute("CREATE TABLE t2s(tc TEXT NOT NULL, sc TEXT NOT NULL, PRIMARY KEY(tc, sc)) WITHOUT ROWID")
	cur.execute("CREATE TABLE tedict(tc TEXT NOT NULL, tcdata TEXT NOT NULL, PRIMARY KEY(tc)) WITHOUT ROWID")
	cur.execute("CREATE TABLE firstchars(chr TEXT PRIMARY KEY NOT NULL) WITHOUT ROWID")
	cur.execute("CREATE TABLE zipart(zi TEXT NOT NULL, seq INT NOT NULL, ids TEXT NOT NULL, PRIMARY KEY(zi, seq)) WITHOUT ROWID")
	cur.execute("CREATE TABLE metadata(key TEXT PRIMARY KEY NOT NULL, value INT NOT NULL) WITHOUT ROWID")
	cur.execute("PRAGMA user_version = 2")
	# 记下哪些释义来自 builtin_dict，写库时标 source
	builtin_comments = set()
	for word, builtin_pron_comments in builtin_dict.items():
		for pron, comments in builtin_pron_comments.items():
			for comment in comments:
				builtin_comments |= {(word, pron, comment)}
	splitter = '/'
	cur.executemany("INSERT OR IGNORE INTO entry(word, pron, seq, comment, source) VALUES(?,?,?,?,?)",
		[(sc, pron, seq, comment, 'builtin' if (sc, pron, comment) in builtin_comments else 'cedict')
			for sc, scdata in cedict.items()
			for pron, comments in scdata.items()
			for seq, comment in enumerate(dict.fromkeys(comments))])
	cur.executemany("INSERT OR IGNORE INTO t2s(tc, sc) VALUES(?,?)",
		[(tc, sc) for tc, scs in ctdict.items() for sc in scs])
	cur.executemany("INSERT INTO tedict(tc, tcdata) VALUES(?,?)",
		[(tc, '\n'.join([f'{k}\t{splitter.join(v)}' for k, v in tcdata.items()])) for tc, tcdata in tedict.items()])
	cur.executemany("INSERT INTO firstchars(chr) VALUES(?)", [(ch,) for ch in firstchars])
	for zi, ids in load_zipart().items():
		cur.executemany("INSERT INTO zipart(zi, seq, ids) VALUES(?,?,?)",
			[(zi, seq, part) for seq, part in enumerate(ids)])
	cur.executemany("INSERT INTO metadata(key, value) VALUES(?,?)",
		[('schema_version', 2), ('cedict_maxkeylen', cedict_maxkeylen), ('tedict_maxkeylen', tedict_maxkeylen)])
	con.commit()

	ctdict ={tc: list(scs) for tc, scs in ctdict.items()}
	with open("cedict_meta.json", "w", encoding="utf-8") as fw:
		meta = {
			"ctdict": ctdict,
			"firstchars": "".join(firstchars),
			"cedict_maxkeylen": cedict_maxkeylen,
			"tedict_maxkeylen": tedict_maxkeylen
		}
		json.dump(meta, fw, indent=4, ensure_ascii=False)
