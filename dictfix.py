#!/usr/bin/env python3
# -*- coding: utf-8 -*
# madtran 的规则表与内建词典。在更新字典之前导入。

also_checkers = [
	"variant of ",
	"equivalent of ",
	"equivalent: ",
	"see ",
	"see also ",
	"also written ",
	'used in ',
]
unwant_checkers = [
	'CL:',
	'pr.',
	'used before ',
	'abbr. ',
	'[', ']', '|',
	'classifier',
	'interjection of ',
	'Kangxi radical ',
	'radical in Chinese',
	'opposite:',
	'courtesy or style name traditionally given to males aged 20 in dynastic China',
	'prefix for ',
	'suffix used ',
	'noun suffix',
	'diminutive suffix',
	'as suffix ',
	'nominalizing suffix',
	'adjective suffix',
	'verb suffix',
	'ship suffix',
	'interjection indicating',
]
relation_checkers = [('单', 'unit of ')]
to_be_removed = ['fig.', 'lit.', 'sb', 'sth', '...']
to_be_removed_heading = [
	'to ',
	'refers to ',
	'marker of ',
	'marker for ',
	'marker used ',
]
to_remove_ending_punctuations = set(';.?!')

particle_checkers_starting = [
	"particle expressing ",
	"particle introducing ",
	"particle marking ",
	"particle indicating ",
	"particle implying ",
	"particle intensifying ",
	"particle in old Chinese ",
	"particle similar to ",
	"particle equivalent to ",
	"particle signaling ",
	"particle for ",
	"particle used ",
	"particle placed ",
	"particle calling ",
]

particle_checkers_ending = [
	"interrogative particle",
	"introductory particle",
	"grammatical particle",
	"possessive particle",
	"question particle",
	"modal particle",
	"final particle",
]

rule_for_using_pinyin = [
	"phonetic",
	"final particle",
	'postfix indicating ',
	'feminine suffix',
]

place_name_hints = [
	"Province",
	"province",
	"County",
	"county",
	"District",
	"district",
	"City",
	"city",
	"Village",
	"village",
	"Banner",
	"banner",
]

mountain_name_hints = [
	"Mt. ",
	"Mt ",
]

preservable_unwants = [
	"surname ",
]

builtin_rules = {
	"虾米": {"xia1 mi3": ["small shrimp", "dried shelled shrimps"]},
}

exclusion_rules = {
	"P": {"femme"},
	"菜": {"type"},
	"高": {"your"},
	"把": {"handlebar"},
	"得": {"contented"},
	"鱼": {"surname Yu"},
	"个": {"individual"},
	"会": {"gathering", "union"},
	"有": {"-ful", "-ed", "-al"},
	"是": {"correct", "right", "true", "very well"},
	"之": {"him", "her", "it"},
	"屁": {"nonsense", "what", "a damn thing"},
	"右": {"the right side as the side of precedence"},
	"死": {"impassable", "uncrossable", "inflexible", "rigid", "extremely", "damned"},
	"克": {"to be able to", "to subdue", "to restrain", "to overcome", "to overthrow"},
	"呢": {"used to mark a slight pause or emphasis in speech", "indicating that a state or situation still holds", "ne"},
	"马": {"knight in Western chess", "horse or cavalry piece in Chinese chess", "surname Ma"},
	"定位": {"niche"},
	"白菜": {"sometimes used to refer to bok choy"},
	"一发": {"complete one's hand within a single turn after declaring riichi"},
	"PUA": {"a person who does so"},
}

builtin_dict = {
	"是": {"shi4": ["is"]},
	"鱼": {"yu2": ["fish"]},
	"之": {"zhi1": ["~'s"]},
	"死": {"si3": ["dead"]},
	"啊": {"a5": ["ah", "oh", "eh", "what"]},
	"底火": {"di3 huo3": ["primer"]},
	"莽夫": {"mang3 fu1": ["brute"]},
	"期货": {"qi1 huo4": ["futures"]},
	"一发": {"yi1 fa1": ["one shot"]},
	"不疼": {"bu4 teng2": ["don't hurt"]},
	"熟女": {"shu2 nv3": ["mature woman"]},
	"丈育": {"zhang4 yu4": ["illiteracy"]},
	"皮靴": {"pi2 xue1": ["leather boots"]},
	"原版": {"yuan2 ban3": ["original version"]},
	"一把": {"yi1 ba3": ["a handful", "a round"]},
	"就行": {"jiu4 xing2": ["that works", "that will do"]},
	"EMP": {"E M P": ["EMP"]},
	"CPU": {"C P U": ["CPU", "PUA"]},
	"PCB": {"P C B": ['printed circuit board']},
	"萃取液": {"cui4 qu3 ye4": ["extract"]},
	"死不了": {"si3 bu4 liao3": ["won't die"]},
	"所有的": {"suo3 you3 de5": ["all of the"]},
	"不知道": {"bu4 zhi1 dao4": ["don't know"]},
	"大姐姐": {"da4 jie3 jie5": ["elder sister"]},
	"电路板": {"dian4 lu4 ban3": ['circuit board']},
	"不认识": {"bu2 ren4 shi5": ["don't know them"]},
	"信不信": {"xin4 bu2 xin4": ["believe it or not"]},
	"双性人": {"shuang1 xing4 ren2": ["intersex person"]},
	"死死的": {"si3 si3 de5": ["inflexible", "extremely", "rigid"]},
	"𰻝𰻝面": {"biang2 biang2 mian4": ["broad belt-shaped noodles"]},
	"专升本": {"zhuan1 sheng1 ben3": ["Associate Degree to Bachelor's Degree"]},
	"电子设备": {"dian4 zi3 she4 bei4": ["electronic equipment"]},
	"帽子叔叔": {"mao4 zi5 shu1 shu5": ["boys in blue", "Uncle Hat"]},
}

builtin_synonyms = {
	"鸡吧": "鸡巴",
	"扶她": "双性人",
}
