#!/usr/bin/env python3
# -*- coding: utf-8 -*
# madtran 的规则表与内建词典。在更新字典之前导入。

also_checkers = [ "variant of ", "equivalent of ", "equivalent: ", "see ", "see also ", "also written "]
unwant_checkers = [
	'CL:',
	'pr.',
	'used in ',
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
	'interjection indicating'
]
relation_checkers = [('单', 'unit of ')]
to_be_removed = ['fig.', 'lit.', 'sb ', 'sth ', ' sb', ' sth', 'to ', '...']
to_be_removed_heading = [
	'refers to ',
	'marker of ',
	'marker for ',
	'marker used '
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
	"particle calling "
]

particle_checkers_ending = [
	"interrogative particle",
	"introductory particle",
	"grammatical particle",
	"possessive particle",
	"question particle",
	"modal particle",
	"final particle"
]

rule_for_using_pinyin = [
	"phonetic",
	"final particle",
	'postfix indicating ',
	'feminine suffix'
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
	"banner"
]

mountain_name_hints = [
	"Mt. ",
	"Mt "
]

builtin_rules = {
}

exclusion_rules = {
	"得": {"contented"},
	"个": {"individual"},
	"会": {"gathering", "union"},
	"有": {"-ful", "-ed", "-al"},
	"是": {"correct", "right", "true", "very well"},
	"之": {"him", "her", "it"},
	"的": {"one made of leather", "a waiter", "new one"},
	"把": {"handlebar"},
	"死": {"impassable", "uncrossable", "inflexible", "rigid", "extremely", "damned"},
	"PUA": {"a person who does so"},
	"屁": {"nonsense", "what", "a damn thing"},
	"克": {"to be able to", "to subdue", "to restrain", "to overcome", "to overthrow"},
	"呢": {"used mark a slight pause or emphasis in speech", "indicating that a state or situation still holds", "ne"},
}

builtin_dict = {
	"是": {"shi4": ["is"]},
	"之": {"zhi1": ["~'s"]},
	"死": {"si3": ["dead"]},
	"莽夫": {"mang3 fu1": ["brute"]},
	"CPU": {"C P U": ["CPU", "PUA"]},
	"不知道": {"bu4 zhi1 dao4": ["don't know"]},
	"大姐姐": {"da4 jie3 jie5": ["elder sister"]},
	"死不了": {"si3 bu4 liao3": ["won't die"]},
	"死死的": {"si3 si3 de5": ["inflexible", "extremely", "rigid"]},
	"帽子叔叔": {"mao4 zi5 shu1 shu5": ["boys in blue", "Uncle Hat"]},
	"鱼香肉丝": {"yu2 xiang1 rou4 si1": ["pork strips stir-fried with yuxiang, a seasoning of Chinese cuisine that typically contains garlic, scallions, ginger, sugar, salt, chili peppers etc"]}
}
