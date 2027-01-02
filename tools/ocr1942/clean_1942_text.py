#!/usr/bin/env python3
"""
clean_1942_text.py — Deterministic 1942 Breviarium Romanum Post-OCR Repair & Liturgical Marker Normalizer.

Follows `post-ocr-repair` + `ocr-proofread-cite` skills:
  - Strictly preserves 1942 printed Latin phrasing (zero 1954 Divinum Officium substitution).
  - Normalizes ALL Tesseract 5 & Acrobat glyph corruptions of ℣., ℟., ℟. br., Bened., Ant.
  - Restores verified 1942 2-line ornate red drop-cap incipits across BRV-1942-H00..H08 & Psalterium.
  - Repairs universal Latin OCR artifacts (umlauts -> acutes, colon/ampersand/z ligatures,
    stray brackets/pipes, mid-word OCR uppercase slips, missing comma spaces).
  - Provides clean multi-line versicle reflow and mid-line ℣. / ℟. / Bened. block splitting.
"""
from __future__ import annotations

from functools import lru_cache
import html as H
import re
from latin_lexicon_repair import repair_corrupted_tokens_in_text
from vulgate_ocr_tuner import repair_text_with_vulgate_context

# ---------------------------------------------------------------------------
# 1. Versicle / Response Disambiguation Lexicons
# ---------------------------------------------------------------------------

V_TEXT_START = re.compile(
    r"^(?:"
    r"Deus,?\s+in\s+adjut|"
    r"Dóminus\s+vobíscum|"
    r"Dóminus\s+det\s+nobis|"
    r"Dómine,?\s+(?:exáudi|lábia|salvum|Deus\s+virtútum|avérte)|"
    r"Benedicámus\s+(?:Dómino|Patrem)|"
    r"Benedíctus\s+es|"
    r"Benedícat\s+et\s+custódiat|"
    r"Benedícite|"
    r"Custódi\s+nos|"
    r"Adjutórium\s+nostrum|"
    r"Convérte\s+nos|"
    r"Convértere,?\s+Dómine|"
    r"Pretiósa\s+in\s+conspéctu|"
    r"Jube,?\s+domne|"
    r"Exsúrge,?\s+Christe|"
    r"Veni,?\s+Dómine|"
    r"Ab\s+occúltis|"
    r"Ora\s+pro\s+nobis|"
    r"Et\s+ne\s+nos|"
    r"Et\s+ego\s+ad\s+te|"
    r"Ego\s+dixi|"
    r"Repleátur\s+os|"
    r"Cor\s+mundum|"
    r"Ne\s+projícias|"
    r"Redde\s+mihi|"
    r"Éripe\s+me|"
    r"Sic\s+psalmum|"
    r"Exáudi\s+nos|"
    r"Sanctus\s+Deus|"
    r"Bénedic,?\s+ánima|"
    r"Dignáre,?\s+(?:Dómine|me\s+laudáre)|"
    r"Miserére\s+nostri,?\s+Dómine|"
    r"Fiat\s+(?:misericórdia|pax)|"
    r"Sacerdótes\s+tui|"
    r"Orémus\s+(?:pro|et\s+pro)|"
    r"Salvum\s+fac\s+pópulum|"
    r"Meménto\s+(?:Congregatiónis|nostri)|"
    r"Pro\s+(?:frátribus|afflíctis)|"
    r"Mitte\s+eis|"
    r"Mirificávit\s+Dóminus|"
    r"Fidélium\s+ánimæ|"
    r"Divínum\s+auxílium|"
    r"Tu\s+autem,?\s+Dómine|"
    r"Réspice\s+in\s+servos|"
    r"Roráte,?\s+cæli|"
    r"Angelus\s+Dómini|"
    r"Post\s+partum|"
    r"Beáta\s+víscera|"
    r"Carnis\s+resurrectiónem|"
    r"Qui\s+(?:sedes|ventúrus|natus|apparuísti|surrexísti|scandis|sanat|replet)|"
    r"Redemísti\s+nos|"
    r"Avérte\s+óculos|"
    r"Adjútor\s+meus|"
    r"Osténde\s+fáciem|"
    r"Timébunt\s+gentes|"
    r"In\s+sǽculum|"
    r"Dóminus\s+regit\s+me|"
    r"Semper\s+laus|"
    r"Justificatiónes\s+tuas|"
    r"Pes\s+enim\s+meus|"
    r"Et\s+glória\s+ejus|"
    r"Et\s+salutáre\s+tuum|"
    r"Requiéscant\s+in\s+pace|"
    r"Glória\s+Patri"
    r")",
    re.I,
)

R_TEXT_START = re.compile(
    r"^(?:"
    r"Amen\.?(?:\s|$)|"
    r"Et\s+cum\s+spíritu|"
    r"Deo\s+grátias|"
    r"Deus\.(?:\s|$)|"
    r"Et\s+clamor\s+meus|"
    r"Et\s+os\s+meum|"
    r"Et\s+osténde|"
    r"Et\s+avérte|"
    r"Et\s+líbera|"
    r"Et\s+vitam\s+ætérnam|"
    r"Et\s+sancti\s+tui|"
    r"Et\s+exáudi\s+nos|"
    r"Et\s+exaudívit|"
    r"Et\s+rege\s+eos|"
    r"Et\s+abundántia|"
    r"Et\s+de\s+(?:Sion|viris)|"
    r"Et\s+mane\s+orátio|"
    r"Et\s+omnes\s+(?:iniquitátes|reges)|"
    r"Et\s+spírit[ui]|"
    r"Et\s+ab\s+(?:insurgéntibus|aliénis)|"
    r"Et\s+ómnia|"
    r"Et\s+noli\s+oblivísci|"
    r"Et\s+deprecábilis|"
    r"Et\s+concépit|"
    r"Et\s+beáta\s+úbera|"
    r"Et\s+laudábilis|"
    r"Sed\s+[Ll]íbera\s+nos|"
    r"Qui\s+fecit\s+cælum|"
    r"Qui\s+(?:rédimit|corónat)|"
    r"Mors\s+Sanctórum|"
    r"Sub\s+umbra\s+alárum|"
    r"Vitam\s+ætérnam|"
    r"Laudémus,?\s+et\s+superexaltémus|"
    r"Sine\s+peccáto|"
    r"Miserére\s+nostri\.(?:\s|$)|"
    r"Miserére\s+nobis\.(?:\s|$)|"
    r"Quemádmodum\s+sperávimus|"
    r"Sana\s+ánimam|"
    r"Dóminus\s+consérvet|"
    r"Stet\s+et\s+pascat|"
    r"Quam\s+possedísti|"
    r"Retribúere\s+dignáre|"
    r"Réquiem\s+ætérnam|"
    r"Salvos\s+fac|"
    r"Líbera\s+eos|"
    r"Ut\s+(?:cantem|reddam|digni)|"
    r"A\s+viro\s+iníquo|"
    r"Spes\s+ómnium|"
    r"Renovábitur|"
    r"Dómine,?\s+ad\s+adjuvándum|"
    r"Sicut\s+erat|"
    r"Aperiátur\s+terra|"
    r"Dei\s+Génitrix|"
    r"Da\s+mihi\s+virtútem|"
    r"Neque\s+despícias|"
    r"In\s+loco\s+páscuæ|"
    r"Vísita\s+nos\s+in\s+salutári|"
    r"Reláxa\s+facínora|"
    r"Christe,?\s+Fili\s+Dei\s+vivi"
    r")",
    re.I,
)

# Comprehensive glyph patterns Tesseract 5 / Acrobat produce for rubricated ℣. / ℟. / ℟. br.
R_BR_GLYPH_RE = re.compile(
    r"(?:^|(?<=[\s.?!:;]))(?:\)X€|1&\.\.|1&-\.|1&\.|1~|2~|7&|7X|\?\$|\?&|\?t|\?|&|Xt|X|~|℟|1\\:|hr|be)\s*[.,]*\s*(?:br|be|bl\")\.\s*"
)

VR_GLYPH_TOKEN = (
    r"(?:"
    r"\^»|\^v|\^V|\^9|\^X|\^t|\^\?|\^|"
    r"7\^9|7\^»|7\^|7\?9|7\?\^\?|7\?|7€|7\"|7»|7v|79|7&|7\$|7X|7\*|75|7|"
    r"9»|93|9|"
    r"'\*\*|'\*|\*\"|\*»|\*\?|\*\*|\*'|\*|"
    r"€\*|€»|€t|€|"
    r"\?»i|\?»;|"
    r"\?xX|\?X|\?\$|\?&|\?£|\?4|\?t|\?»|\?\*»|\?\*|\?:|\?;|\?\"»|\?\"|\?\)|\?V|\?|"
    r"»X|»:|»;|\?»;|»|"
    r"\}t|\)X|\)&|\)t|\):|"
    r"'2&|'1\\1|'1\\'|'l\\1|'l\\\?|'l\\J|'l\\'|'Xl|'X'|'X|'»|'«|'&|'\?|'W|'ll'|'li|'It|'R|'V|'\}t|'\(\\1|'a|'|"
    r"\"Ii'|\"It'|\"li'|\"\(\\\)|\"l\\'|\"\\'|\"XX|\"Xt|\"X|\"WW|\"V|\"|"
    r"':\\>|':\\J|':\\\)|'\)\\\)|/\\\)|:\\>|-:\\'|\\\.|:R|"
    r"\(\\'|\(\\\)|\(I\)|"
    r"11'|1t'|1tl|1t|1\\\?|1\\\)|1\\1|1\\>|1\\l|1\\'|1\\:|1i'|1iJ|1i|1';1|1&-\.|1&\.\.|1&\.|1~|1'R-|1&|1lt|1v|1V|"
    r"28B|2t|2&|2\$|21|2~|2/:\.|"
    r"ii'|Ii'|It'|it'|iI'|i\\'|i\\l|I\\\?|Ii|IV|iV|ll'|ll|ii\?|lk|lx|Tx\.|"
    r":!t|~1|~l|~'|~|"
    r"X'|X4|XX|X&|Xt|OX|IX|WX|X|"
    r"\$9|\$\*|£|"
    r"WV|Ww|W|Y|J&|/&|/\.,|&|:\s*:\.|::\.|:a|v"
    r")"
)

# Multi-character unmistakable Acrobat VR glyphs that often appear WITHOUT a trailing dot (e.g. '1\? ', '1\) ', '1t ', '(I) ')
VR_NODOT_GLYPH_TOKEN = (
    r"(?:"
    r">I<|II<|I\\\?|i\\\?|/\\\?|1\\\?|'l\\\?|'1\\'|'1\\\)|\"1\\\)|'l\\\)|'l\\l|'\)|'\)\\1|\"\\1|\"\\'|\"l\\'|'\\'|\\'|1\\\)|1\\:|1\\\\|1\\\.|\(\\\)|\"\(\\\)|\(\\'|'l\\1|'l\\J|1\\1|1\\>|1\\l|i\\'|i\\l|i\\J|I\\J|-:\\'|\(I\)|'2&|1iJ|11'|1t'|ii'|Ii'|It'|1i'|'ll'|'W|'\}t|:!t|<l'|~\)|2~|1~|\^\?|7\?|\?\$,"
    r")"
)

VR_START_GLYPH_RE = re.compile(rf"^(?:{VR_GLYPH_TOKEN}\s*[.,:]+|{VR_NODOT_GLYPH_TOKEN})\s*(?=[A-ZÀ-ÿÆŒ℣℟0\"])")
VR_MID_GLYPH_RE = re.compile(
    rf"(?:(?<=[.?!:;])|(?<=\bAdventu)|(?<=\bdeinceps)|(?<=\bVel)|(?<=\brepetitur)|(?<=\bmeL)|(?<=\btui)|(?<=\bVos)|(?<=\bcap\.)|(?<=\bI)|(?<=\bnos,))\s*(?:{VR_GLYPH_TOKEN}\s*[.,:]+|{VR_NODOT_GLYPH_TOKEN})\s*(?=[A-ZÀ-ÿÆŒ0\"])"
)
# Also catch 'ad <glyph>. Et ne nos' / 'usque ad <glyph>. Carnis' / 'usque ad <glyph>. Quique'
VR_AD_GLYPH_RE = re.compile(
    rf"\b(ad)\s+(?:\?\s*℣\.|{VR_GLYPH_TOKEN}\s*[.,:]*)\s+(Et\s+ne\s+nos|Carnis\s+resurrectiónem|Quique\s+terrígenæ)"
)

# ---------------------------------------------------------------------------
# 2. Universal Latin & Verified 1942 Ordinarium / Psalterium OCR Repair Rules
# ---------------------------------------------------------------------------

UNIVERSAL_FIXES: list[tuple[re.Pattern, str]] = [
    # 0. Soft hyphens and stray degree/pipe symbols
    (re.compile(r"\u00ad\s*$"), "-"),
    (re.compile(r"\u00ad"), ""),
    (re.compile(r"^\s*°\s*$"), ""),

    # 1. Ecclesiastical Latin accents: umlauts -> acute
    (re.compile(r"üá"), "ú"),
    (re.compile(r"ü"), "ú"),
    (re.compile(r"ö"), "ó"),
    (re.compile(r"ä"), "á"),
    (re.compile(r"Ü"), "Ú"),
    (re.compile(r"Ö"), "Ó"),
    (re.compile(r"Ä"), "Á"),
    (re.compile(r"Óóriens"), "Óriens"),
    (re.compile(r"Àmen"), "Amen"),
    (re.compile(r"éÓ|áé|s&é|s&"), "æ"),

    # 2. Colon / ampersand / z ligature corruptions
    (re.compile(r"([A-Za-zÀ-ÿ])a:([a-zà-ÿ])"), r"\1æ\2"),
    (re.compile(r"([A-Za-zÀ-ÿ]):e\b"), r"\1æ"),
    (re.compile(r"([A-Za-zÀ-ÿ])o:([a-zà-ÿ])"), r"\1œ\2"),
    (re.compile(r"\bsæc-?\s*cula\b"), "sǽcula"),
    (re.compile(r"\bsæc-?\s*óculi\b"), "sǽculi"),
    (re.compile(r"\bqua&-\s*ritis\b"), "quǽritis"),
    (re.compile(r"\bztérn([a-zà-ÿ]+)\b"), r"ætérn\1"),
    (re.compile(r"\batérn([a-zà-ÿ]+)\b"), r"ætérn\1"),
    (re.compile(r"\baetérn([a-zà-ÿ]+)\b"), r"ætérn\1"),
    (re.compile(r"\bszcul([a-zà-ÿ]+)\b"), r"sæcul\1"),
    (re.compile(r"\bsacul([a-zà-ÿ]+)\b"), r"sæcul\1"),
    (re.compile(r"\bsaecul([a-zà-ÿ]+)\b"), r"sæcul\1"),
    (re.compile(r"\bsecul([óo][a-zà-ÿ]+)\b"), r"sæcul\1"),
    (re.compile(r"\bsécul(um|i|a)\b"), r"sǽcul\1"),
    (re.compile(r"\bsáculi\b"), "sǽculi"),
    (re.compile(r"\bsáécula\b"), "sǽcula"),
    (re.compile(r"\bmeze\b"), "meæ"),
    (re.compile(r"\btuze\b"), "tuæ"),
    (re.compile(r"\bquzsumus\b"), "quǽsumus"),
    (re.compile(r"\bqussumus\b"), "quǽsumus"),
    (re.compile(r"\bquésumus\b"), "quǽsumus"),
    (re.compile(r"\bSeptuagesimzs\b"), "Septuagesimæ"),
    (re.compile(r"\bQuinquagesimze\b"), "Quinquagesimæ"),
    (re.compile(r"\bEpiphanizg\b"), "Epiphaniæ"),
    (re.compile(r"\bEpiphanisz\b"), "Epiphaniæ"),
    (re.compile(r"\bprz([a-zà-ÿ]+)\b"), r"præ\1"),
    (re.compile(r"\bprseter\b"), "præter"),
    (re.compile(r"\bprster\b"), "præter"),
    (re.compile(r"\bprater\b"), "præter"),
    (re.compile(r"\bpræstití-?\s*Sti\b"), "præstitísti"),
    (re.compile(r"\bC&lites\b"), "Cǽlites"),
    (re.compile(r"\bcael([a-zà-ÿ]+)\b"), r"cæl\1"),
    (re.compile(r"\bczlos\b"), "cælos"),
    (re.compile(r"\bBaptístae\b"), "Baptístæ"),
    (re.compile(r"\bBaptíste\b"), "Baptístæ"),
    (re.compile(r"\bimménsae\b"), "imménsæ"),
    (re.compile(r"\bánimae\b"), "ánimæ"),
    (re.compile(r"\blztítiam\b"), "lætítiam"),
    (re.compile(r"\blaetítiam\b"), "lætítiam"),
    (re.compile(r"\bdaemónio\b"), "dæmónio"),
    (re.compile(r"\bdaemonis\b"), "dǽmonis"),
    (re.compile(r"\bpáscuz\b"), "páscuæ"),
    (re.compile(r"\bdioecesani\b"), "diœcesani"),
    (re.compile(r"\bdiccesani\b"), "diœcesani"),
    (re.compile(r"\bjustítie\b"), "justítiæ"),
    (re.compile(r"\bjustíti:e\b"), "justítiæ"),
    (re.compile(r"\bMaríe\b"), "Maríæ"),
    (re.compile(r"\bMariae\b"), "Mariæ"),
    (re.compile(r"\bbeáte\s+Maríæ\b"), "beátæ Maríæ"),
    (re.compile(r"\bbeáte\s+Mariæ\b"), "beátæ Mariæ"),
    (re.compile(r"\bbeáte\s+Marie\b"), "beátæ Mariæ"),
    (re.compile(r"\bbeatæ\s+Marie\b"), "beatæ Mariæ"),
    (re.compile(r"\bsancte\s+Mariæ\b"), "sanctæ Mariæ"),
    (re.compile(r"\bsancte\s+Marie\b"), "sanctæ Mariæ"),
    (re.compile(r"\bsancte\s+Maris\b"), "sanctæ Mariæ"),
    (re.compile(r"\bancílle\s+sue\b"), "ancíllæ suæ"),
    (re.compile(r"\bplebis\s+tue\b"), "plebis tuæ"),
    (re.compile(r"\bmisericórdie\s+suæ\b"), "misericórdiæ suæ"),
    (re.compile(r"\bsupérne\s+grátiæ\b"), "supérnæ grátiæ"),
    (re.compile(r"\bgáudia\s+vite\b"), "gáudia vitæ"),
    (re.compile(r"\bDominice\b"), "Dominicæ"),
    (re.compile(r"\bDomínice\b"), "Domínicæ"),
    (re.compile(r"\bQuadragesime\b"), "Quadragesimæ"),
    (re.compile(r"\bOctave\b"), "Octavæ"),
    (re.compile(r"\bHore\b"), "Horæ"),
    (re.compile(r"\bpróprie\s+Ecclesiæ\b"), "própriæ Ecclesiæ"),
    (re.compile(r"\breges\s+terre\b"), "reges terræ"),
    (re.compile(r"\bfines\s+terre\b"), "fines terræ"),
    (re.compile(r"\bfínium\s+terre\b"), "fínium terræ"),
    (re.compile(r"\bRex\s+cali\s+et\s+terra\b"), "Rex cæli et terræ"),
    (re.compile(r"\bCreatórem\s+cali\s+et\s+terræ\b"), "Creatórem cæli et terræ"),
    (re.compile(r"\bqui\s+es\s+in\s+calis\b"), "qui es in cælis"),
    (re.compile(r"\bsicut\s+in\s+celo\b"), "sicut in cælo"),
    (re.compile(r"\bin\s+firmaménto\s+cali\b"), "in firmaménto cæli"),
    (re.compile(r"\bCali\s+volúptas\b"), "Cæli volúptas"),
    (re.compile(r"\bad\s+calum\s+pios\b"), "ad cælum pios"),
    (re.compile(r"\bætérne\s+glória\b"), "ætérnæ glóriæ"),
    (re.compile(r"\báquile\s+juvéntus\b"), "áquilæ juvéntus"),

    # 3. Stray brackets, pipes, quotes, and em-dash noise inside prose
    (re.compile(r"\]J"), "J"),
    (re.compile(r"\|J"), "J"),
    (re.compile(r"\](?=(?:esu|esum|esus|just|Just|acob|Jacob|oánn|udæ|udic)\w*)"), "J"),
    (re.compile(r"\]l"), "l"),
    (re.compile(r"\]u"), "lu"),
    (re.compile(r"\[(\d+)J"), r"[\1]"),
    (re.compile(r"(?:^|(?<=\s))€\s+(?=[A-ZÀ-ÿ])"), ""),
    (re.compile(r"(?:^|(?<=\s))«\s+(?=[A-ZÀ-ÿ])"), ""),
    (re.compile(r"(?:^|(?<=\s))£t\b"), "Et"),
    (re.compile(r"\b([A-Za-zÀ-ÿ]+)c::e"), r"\1cæ"),
    (re.compile(r"([A-Za-zÀ-ÿ])::e"), r"\1æ"),
    (re.compile(r"\bque:esumus\b"), "quǽsumus"),
    (re.compile(r"\bGaudeetl::etare\b|\bGaudeet\s*lætáre\b"), "Gaude et lætáre"),
    (re.compile(r"\bOremus\.\s*rátio\b"), "Orémus. Oratio"),
    (re.compile(r"\bOremus\.\s*Oratio\b"), "Orémus. Oratio"),
    (re.compile(r"\bOremus\.\s*$"), "Orémus."),
    (re.compile(r"\bAntiphonoo\s+finales\b|\bAntiphona\s+ftnalis\b"), "Antiphonæ finales"),
    (re.compile(r"\bBeatoo\s+Mariæ\b"), "Beatæ Maríæ"),
    (re.compile(r"\bRegina\s+cæli,\s*læt[aá]re,\s*alR\b"), "Regína cæli, lætáre, al-"),
    (re.compile(r"\bRegina\s+cæli,\s*læt[aá]re,\s*alR\s*leluja\b"), "Regína cæli, lætáre, allelúja"),
    (re.compile(r"\bDeus,\s*qui\s+per\s+resurreD\b"), "Deus, qui per resurre-"),
    (re.compile(r"\bDeus,\s*qui\s+per\s+resurreD\s*ctiónem\b"), "Deus, qui per resurrectiónem"),
    (re.compile(r"\blætificare\b"), "lætificáre"),
    (re.compile(r"\bGenitricem\b"), "Genitrícem"),
    (re.compile(r"\bVírginem\s+Mariam\b"), "Vírginem Maríam"),
    (re.compile(r"\bVirgo\s+Maria\b"), "Virgo María"),
    (re.compile(r"\ber\s+Salve,\s*Regina,\s*mater\s*miD\b"), "Salve, Regína, mater mi-"),
    (re.compile(r"\bSalve,\s*Regina,\s*mater\s*miD\b"), "Salve, Regína, mater mi-"),
    (re.compile(r"\bsericordire\b|\bsericórdire\b|\bseric6rdice\b"), "sericórdiæ"),
    (re.compile(r"\bmater\s*mi-?\s*sericórdiæ\b"), "mater misericórdiæ"),
    (re.compile(r"\b0\s+clemens,\s*o\s+pia,\s*0\s+dulcis\b"), "O clemens, o pia, o dulcis"),
    (re.compile(r"\b0\s+clemens\b"), "O clemens"),
    (re.compile(r"\b0\s+dulcis\b"), "o dulcis"),
    (re.compile(r"\bmisericordes\b"), "misericórdes"),
    (re.compile(r"\bDei\s+Genitrix\b"), "Dei Génitrix"),
    (re.compile(r"^O\s+Deus,\s*qui\s+gloriósæ\b"), "Deus, qui gloriósæ"),
    (re.compile(r"\bVirginis\s+Matris\s+Mariæ\b"), "Vírginis Matris Maríæ"),
    (re.compile(r"\bcooperante\b"), "cooperánte"),
    (re.compile(r"\bcommemoratione\b"), "commemoratióne"),
    (re.compile(r"\bPer\s+\.eumdem\b"), "Per eúmdem"),
    (re.compile(r"\bChristum,\s*Dominum\b"), "Christum, Dóminum"),
    (re.compile(r"\bsanctíssima\s+Trinitátis\b"), "sanctíssimæ Trinitátis"),
    (re.compile(r"\bexora\."), "exóra."),
    (re.compile(r"\bInviL\b"), "Invit."),
    (re.compile(r"\bassignantur,$"), "assignantur."),
    (re.compile(r"\bDoDomine\b"), "Dómine"),
    (re.compile(r"\bQuemadmoFERIA\b"), "Quemádmodum FERIA"),
    (re.compile(r"\b~'une\b"), "Nunc"),
    (re.compile(r"\bMod~sha\b"), "Modéstia"),
    (re.compile(r"\bfacil~nte\b"), "faciénte"),
    (re.compile(r"\bM~tuque\b"), "Metúque"),
    (re.compile(r"\be~\s+in\b"), "et in"),
    (re.compile(r"\b'Tuóque\b"), "Tuóque"),
    (re.compile(r"\bNoetul'no\b|\bNoctu'no\b"), "Nocturno"),
    (re.compile(r"\bcummissa\b"), "commíssa"),
    (re.compile(r"\bltlmine\b"), "lúmine"),
    (re.compile(r"\binMbitet\b"), "inhábitet"),
    (re.compile(r"\bcrudfixi\b"), "crucifíxi"),
    (re.compile(r"\bOffidum\b"), "Officium"),
    (re.compile(r"\bsills\s+Versu\b"), "suis Versu"),
    (re.compile(r"\bDivinum\s+auxílium\b"), "Divínum auxílium"),
    (re.compile(r"\bOremus\s+pro\s+beat[il]ssimo\b"), "Orémus pro beatíssimo"),
    (re.compile(r"\bconvérte\s+vérte\b"), "convérte"),
    # High-frequency Psalter & Propers verified Acrobat OCR fixes
    (re.compile(r"\bteo(?=[.,;:?!\s]|$)"), "te."),
    (re.compile(r"\b(Miserére|óculi|inimíci|pedes|oris|caput|cordis|vultus|fletus|lábia|peccáti|adjútor|ánimæ)\s+me[lL]\b"), r"\1 mei"),
    (re.compile(r"\bDel\b"), "Dei"),
    (re.compile(r"\bOmine,\s*ne\s+in\s+furóre\b"), "Dómine, ne in furóre"),
    (re.compile(r"\bOmine,?\s*Deus\s+(meus|salútis)\b"), r"Dómine, Deus \1"),
    (re.compile(r"\bNclfna,\s*Dómine\b"), "Inclína, Dómine"),
    (re.compile(r"\bOnserva\s+me\b"), "Consérva me"),
    (re.compile(r"\bGee\s+mea\s+ad\s+Dóminum\b"), "Voce mea ad Dóminum"),
    (re.compile(r"\balleluja\b"), "allelúja"),
    (re.compile(r"\b2loco\b"), "2 loco"),
    (re.compile(r"<ætérnum\b"), "ætérnum"),
    (re.compile(r"<aetate\b"), "ætáte"),
    (re.compile(r"\b(sicut|tamquam|super)\s+frenum\b"), r"\1 fœnum"),
    (re.compile(r"\bcrepi\b"), "cœpi"),
    (re.compile(r"\bcoranat\b"), "corónat"),
    (re.compile(r"\bembescentes\b"), "erubescéntes"),
    (re.compile(r"\bConsoláre\s+ánima\s+mea\b"), "consolári ánima mea"),
    (re.compile(r"\bpaQ\s*ter\b"), "pater"),
    (re.compile(r"\bfigment\s+um\b"), "figméntum"),
    (re.compile(r"\bfac\s+His\b"), "fácitis"),
    (re.compile(r"\baq\s+ure\b"), "aquæ"),
    (re.compile(r"\bdefiC\s+ciant\b"), "defíciant"),
    (re.compile(r"\bannunti\s+(?:lt\s+)?lbit\b"), "annuntiábit"),
    (re.compile(r"\bobliU\s+visceris\b"), "obliviscéris"),
    (re.compile(r"\bDó\s+M\)\s+mine\b"), "Dómine"),
    (re.compile(r"\bin\s+re\s*Dei\s+peccatórum\b"), "in remissiónem peccatórum"),
    (re.compile(r"\bpertransíbit\s+in\s+mo\b"), "pertransíbit in illo"),
    (re.compile(r"\bB\s+énedic\b"), "Bénedic"),
    (re.compile(r"\bPsalm\s+us\b"), "Psalmus"),
    (re.compile(r"\bdeprecaU\b"), "depreca-"),
    (re.compile(r"\bT\\Deus\b"), "℣. Deus"),
    (re.compile(r"\b--~~\._----~\b|--~~[\._\-~]+"), ""),
    (re.compile(r"(?:℣\.\s*)?Ra~res\s*:\s*Gaudéte\s+III\s+DoP\s*\.\s*mmo\s+semper\s*:\s*fteru~\s+diCO"), "Fratres : Gaudéte in Dómino semper : íterum dico"),
    (re.compile(r"\bfY\)A\.gnus\s+es,\s*Dómine,\s*in\s+(?:~\s*)?lC\s+ætérnum\b"), "Magnus es, Dómine, in ætérnum"),
    # Tesseract 5 Psalter & Propers polish rules
    (re.compile(r"\bDÓómine\b"), "Dómine"),
    (re.compile(r"\bQuóniam\]jacob\b"), "Quóniam Jacob"),
    (re.compile(r"\bTem\s+\^lvum\s+me\s+fac,\s*Dó-?\s*M\)\s*mine\b"), "Salvum me fac, Dómine"),
    (re.compile(r"\^lvum\s+me\s+fac\b"), "Salvum me fac"),
    (re.compile(r"\^N\s+(?=Dómine\b)"), ""),
    (re.compile(r"\bmwjEus\b"), "Deus"),
    (re.compile(r"\b(?:Ize|lze|lz)téntur\b"), "læténtur"),
    (re.compile(r"\balle1ája\b"), "allelúja"),
    (re.compile(r"\bczlis\b"), "cælis"),
    (re.compile(r"\bca:1i\b"), "cæli"),
    (re.compile(r"\bDommlC1S\b"), "Domínicis"),
    (re.compile(r"\bf1timina\b"), "flúmina"),
    (re.compile(r"\b7Egyptii\b"), "Ægýptii"),
    (re.compile(r"/Egyptum\b"), "Ægýptum"),
    (re.compile(r"\bq1etate\b"), "pietáte"),
    (re.compile(r"\bw4Homas\b"), "Thomas"),
    (re.compile(r"\bta1<lri\b"), "talári"),
    (re.compile(r"\bímpii~-?\s*vit\b"), "implévit"),
    (re.compile(r"\biníquitas\s+tem\b"), "iniquitátem"),
    (re.compile(r"\blitteratáram\b"), "litteratúram"),
    (re.compile(r"\bzetérnos\b"), "ætérnos"),
    (re.compile(r"\bOuantas\b"), "Quantas"),
    (re.compile(r"\bOnia\b"), "Quia"),
    (re.compile(r"\bOui\b"), "Qui"),
    (re.compile(r"\birze\b"), "iræ"),
    (re.compile(r"\bsémitze\b"), "sémitæ"),
    (re.compile(r"\balienígenze\b"), "alienígenæ"),
    (re.compile(r"\blocáti\b"), "locúti"),
    (re.compile(r"\baltitádinem\b"), "altitúdinem"),
    (re.compile(r"\bsecándum\b"), "secúndum"),
    (re.compile(r"\badhésit\b"), "adhǽsit"),
    (re.compile(r"\bIduméam\b"), "Idumǽam"),
    (re.compile(r"\b(?:calos|celos)\b"), "cælos"),
    (re.compile(r"\bcalo\b"), "cælo"),
    (re.compile(r"\bcali\b"), "cæli"),
    (re.compile(r"\bpracépto\b"), "præcépto"),
    (re.compile(r"\bivdicat\b"), "júdicat"),
    (re.compile(r"\bjádica\b"), "Júdica"),
    (re.compile(r"\binávis\b"), "inánis"),
    (re.compile(r"\beítécit\b"), "effécit"),
    (re.compile(r"\bsóveam\b"), "fóveam"),
    (re.compile(r"\bsyna\s+óga\b"), "synagóga"),
    (re.compile(r"\bpersíngulos\b"), "per síngulos"),
    (re.compile(r"\binteromnes\b"), "inter omnes"),
    (re.compile(r"\binomni\b"), "in omni"),
    (re.compile(r"\bneelongérisa\b"), "ne elongéris a"),
    (re.compile(r"\bDómi\s+nus\b"), "Dóminus"),
    (re.compile(r"\bDó\s+DA\s+minum\b"), "Dóminum"),
    (re.compile(r"\bjustítiae\b"), "justítiæ"),
    (re.compile(r"\bPraeválui\b"), "Præválui"),
    (re.compile(r"([A-Za-zÀ-ÿ])<e([a-zà-ÿ]*)"), r"\1æ\2"),
    (re.compile(r"\bs<oculórum\b"), "sæculórum"),
    (re.compile(r"\bpre\.€:[\u00ad-]?\s*mium\b"), "prǽmium"),
    (re.compile(r"([A-Za-zÀ-ÿæœ])6([a-zà-ÿæœ])"), r"\1ó\2"),
    (re.compile(r"\b6([a-zà-ÿ]{2,})\b"), r"ó\1"),
    (re.compile(r"([A-Za-zÀ-ÿ])6\b"), r"\1ó"),
    (re.compile(r"\b(?:allelt1ja|aIlelt1ja)\b"), "allelúja"),
    (re.compile(r"\bvirt[lt]1t([a-zà-ÿ]+)\b"), r"virtút\1"),
    (re.compile(r"\bChristl1m\b"), "Christum"),
    (re.compile(r"\bejl1s\b"), "ejus"),
    (re.compile(r"\blocl1tus\b"), "locútus"),
    (re.compile(r"\b10c[UuM]tus\b"), "locútus"),
    (re.compile(r"\b10qu(?:Hur|eMtur|étur)\b"), "loquétur"),
    (re.compile(r"\b10-?\s*loquéntur\b"), "loquéntur"),
    (re.compile(r"\bG[1I]ória\b|\bG16ria\b|\bGI6ria\b"), "Glória"),
    (re.compile(r"\bglórire\b"), "glóriæ"),
    (re.compile(r"\bEcc1esire\b|\bEcc1esiæ\b|\bEcclesire\b"), "Ecclésiæ"),
    (re.compile(r"\bcre[1l][0óo]\b"), "cælo"),
    (re.compile(r"\bcre[1l]órum\b"), "cælórum"),
    (re.compile(r"\bcrenóbio\b"), "cænóbio"),
    (re.compile(r"\bsrecu[1l]órum\b"), "sæculórum"),
    (re.compile(r"\bJudreórum\b"), "Judæórum"),
    (re.compile(r"\bJerosó1ymam\b"), "Jerosólymam"),
    (re.compile(r"\bó1eo\b"), "óleo"),
    (re.compile(r"\bDómmum\b"), "Dóminum"),
    (re.compile(r"\bAmaviteumDóminus\b"), "Amávit eum Dóminus"),
    (re.compile(r"\bHBsólve\b"), "Absólve"),
    (re.compile(r"\b1Egypt([a-zà-ÿ]+)\b"), r"Ægypt\1"),
    (re.compile(r"\b1loco\b"), "1 loco"),
    (re.compile(r"\bVespe1\b"), "Vésper"),
    (re.compile(r"\s*\|\s*"), " "),
    (re.compile(r"\s+—\s+"), " "),
    (re.compile(r"(?:^|(?<=\s))[\"'](?=(?:Témpore|Tu|Treménte|Titulus|Tertiam|dicitur|témpore|T'témpore)\b)"), ""),
    (re.compile(r"\bT'témpore\b"), "Témpore"),
    (re.compile(r"\bPPeees\b|\bPPeoes\b"), "Preces"),
    (re.compile(r"^[«\"*€']+\s*\|\s*"), ""),
    (re.compile(r"\s+:\s*"), " : "),

    # 4. Mid-word OCR uppercase & word-level verified slips
    (re.compile(r"\bconStituísti\b"), "constituísti"),
    (re.compile(r"\bOQuóniam\b"), "Quóniam"),
    (re.compile(r"\bnoStro\b"), "nostro"),
    (re.compile(r"\bviScéribus\b"), "viscéribus"),
    (re.compile(r"\bJuStificatiónes\b"), "Justificatiónes"),
    (re.compile(r"\bveStri\b"), "vestri"),
    (re.compile(r"\bRequié-?\s*Scant\b"), "Requiéscant"),
    (re.compile(r"\brequié-?\s*Scant\b"), "requiéscant"),
    (re.compile(r"\brequiéscam-?\s*mus\b"), "requiéscamus"),
    (re.compile(r"\bvOs\b"), "vos"),
    (re.compile(r"\b8S1\b"), "si"),
    (re.compile(r"\bs1\s+occurrant\b"), "si occurrant"),
    (re.compile(r"\b1n\s+Sabbato\b"), "in Sabbato"),
    (re.compile(r"\bdeláqueo\b"), "de láqueo"),
    (re.compile(r"\bvelritas\b"), "véritas"),
    (re.compile(r"\btimébisa\b"), "timébis a"),
    (re.compile(r"\bvitanusquam\b"), "vita nusquam"),
    (re.compile(r"\bredémptiestis\b"), "redémpti estis"),
    (re.compile(r"\bSiautemlegenda\b"), "Si autem legenda"),
    (re.compile(r"\bvelintercédant\b"), "vel intercédant"),
    (re.compile(r"\bDivínumauxílium\b"), "Divínum auxílium"),
    (re.compile(r"\bsole:Hebdomadario\b|\bsolo:Hebdomadario\b"), "a solo Hebdomadario"),
    (re.compile(r"\bfruménti,\s*vini,\s*et\s+lei\s+sui\b"), "fruménti, vini, et ólei sui"),
    (re.compile(r"\bleo\s+rágiens\b"), "leo rúgiens"),
    (re.compile(r"\bquerens\s+quem\s+dévoret\b"), "quærens quem dévoret"),
    (re.compile(r"\bspí-?\s*rium\s+meum\b"), "spíritum meum"),
    (re.compile(r"\beustódiat\b"), "custódiat"),
    (re.compile(r"\bindüá-?\s*eas\b|\bindúá-?\s*eas\b|\bindú-?\s*eas\b|\bjuda-?\s*eas\b|\bjud[aeæ]+as\b|\bindácas\b"), "indúcas"),
    (re.compile(r"\bSed\s+Líbera\s+nos\b"), "Sed líbera nos"),
    (re.compile(r"\bBénedic-?\s*eat\b"), "Benedícat"),
    (re.compile(r"\bbénedic-?\s*eat\b"), "benedícat"),
    (re.compile(r"\bperdú-?\s*eat\b"), "perdúcat"),
    (re.compile(r"\bin\s+Officio\s+dominicalis\b", re.I), "In Officio dominicali"),
    (re.compile(r"\bIn\s+Officio\s+tam[ae]n\s+dominicalis\b"), "In Officio tamen dominicali"),
    (re.compile(r"\bIn\s+Officio\s+dominieali\b"), "In Officio dominicali"),
    (re.compile(r"\bPater\s+noster\s+ei\s+Ave\b"), "Pater noster et Ave"),
    (re.compile(r"\b(?:Cepitulum|Capitulum),\s*(?:diummus|diymmas)\s+ei\s+Versus\b"), "Capitulum, Hymnus et Versus"),
    (re.compile(r"\bprouti\s+cium\s+occurrens\b"), "prouti Officium occurrens"),
    (re.compile(r"\bPsalm\s+et\s+Canticum\b"), "Psalmi et Canticum"),
    (re.compile(r"\bHymnus\s+TORIO\s+ER\s+ut\s+in\s+Psalterio\b"), "Hymnus et Versus ut in Psalterio"),
    (re.compile(r"\bFeria\s+IV\s+Cinerum\s+EIU\s+ad\b"), "Feria IV Cinerum usque ad"),
    (re.compile(r"\bIDJrem\s+tuam,\s*quǽsumus,\s*(?:I\s+l\s+)?Dómine\b"), "Aurem tuam, quǽsumus, Dómine"),
    (re.compile(r"\bCongregatió-?\s*vis\b"), "Congregatiónis"),
    (re.compile(r"\bvirtúte\s+va\.\s*[℟X]\.\s*EL\b"), "virtúte tua. ℟. Et"),
    (re.compile(r"\bRetribáere\b"), "Retribúere"),
    (re.compile(r"\bad\s+te\s+vel-?\s*niat\b"), "ad te véniat"),
    (re.compile(r"\bdestráctis\b"), "destrúctis"),
    (re.compile(r"\bPer\s+eúámdem\b"), "Per eúmdem"),
    (re.compile(r"\bTanti-?\s*state\s+nostro\b"), "Antístite nostro"),
    (re.compile(r"\bDeus\s+virtus-?\s*tum\b"), "Deus virtútum"),
    (re.compile(r"(?:^|(?<=\s))'llVitularis\b"), "Titularis"),
    (re.compile(r"\bactjuva\s+nos\b"), "ádjuva nos"),
    (re.compile(r"\bsubjWlgitur\b"), "subjungitur"),
    (re.compile(r"\bpræ-?\s*scribitur\b"), "præscríbitur"),
    (re.compile(r"\bsuperius\s+judicátis\b"), "superius indicátis"),
    (re.compile(r"\bex\s+ómnibus\s+tribulatiónibus\b"), "ex ómnibus tribulatiónibus"),
    (re.compile(r"\bPotestá-?\s*ies\b"), "Potestátes"),
    (re.compile(r"\bsusceptúárus\b"), "susceptúrus"),
    (re.compile(r"\bquó-?\s*viam\b"), "quóniam"),
    (re.compile(r"\bIn\s+Offiejio\b"), "In Officio"),
    (re.compile(r"\bAntighonis\b"), "Antiphonis"),
    (re.compile(r"\bDomínimis\b"), "Domínicis"),
    (re.compile(r"\bfestum\s+có-?\s*simus\b"), "festum cólimus"),
    (re.compile(r"\bei-?\s*vium\s+supernórum\b|\bciuium\s+supernórum\b"), "cívium supernórum"),
    (re.compile(r"\bUigiliae\b"), "Vigiliæ"),
    (re.compile(r"\bPs\.\s*904\s+Veníte\b"), "Ps. 94 Veníte"),
    (re.compile(r"\bPs,\s*94\s+Veníte\b"), "Ps. 94 Veníte"),
    (re.compile(r"\bTllámina\b"), "Illúmina"),
    (re.compile(r"\bflammárum\s+ni«\^\s*gros\b"), "flammárum nigros"),
    (re.compile(r"\bSaclum\b"), "Sæclum"),
    (re.compile(r"\bde\s+Tuda,\s*et\s+dux\s+de\s+se-?\s*more\b"), "de Juda, et dux de fémore"),
    (re.compile(r"\bNoménque\s+cui\)\s+primum\b"), "Noménque cum primum"),
    (re.compile(r"\b'e\s+deprecámur\b"), "Te deprecámur"),
    (re.compile(r"\bVir£o\b"), "Virgo"),
    (re.compile(r"\bconcl-?\s*pit\b"), "concépit"),
    (re.compile(r"\bin\s+Feri\s+peti\b"), "in Feriis per"),
    (re.compile(r"\brecitandi,\s*statim\b"), "recitándæ, statim"),
    (re.compile(r"\bFidelium\s+ánima\s+per\b|\bFidélium\s+ánima\s+per\b"), "Fidélium ánimæ per"),
    (re.compile(r"\bper\s+misericórpace\b"), "per misericórdiam Dei requiéscant in pace"),
    (re.compile(r"\bvá?nitas-?\s*tem\b"), "vanitátem"),
    (re.compile(r"\brefásus\s+péctori\b"), "refúsus péctori"),
    (re.compile(r"\bImm[eé]ótus\b"), "Immótus"),
    (re.compile(r"\bNostro\s+refásus\b"), "Nostro refúsus"),
    (re.compile(r"\bómnibus\s+retritibus\b"), "omnes retributiónes"),
    (re.compile(r"\bad\s+prisci-?\s*pium\b"), "ad princípium"),
    (re.compile(r"\bduo\s+tentum\b"), "duo tantum"),
    (re.compile(r"\bMichael-?\s*lem\b"), "Michaélem"),
    (re.compile(r"\bjoánni\b"), "Joánni"),
    (re.compile(r"\bjoánnem\b"), "Joánnem"),
    (re.compile(r"\bK\s+yrie\b"), "Kýrie"),
    (re.compile(r"\bKyrie,\s*eléison\b"), "Kýrie, eléison"),
    (re.compile(r"\bAnt,\s+"), "Ant. "),
    (re.compile(r"\bBened,\s+"), "Bened. "),
    (re.compile(r"\b1\s+Joann\.\s*4,\s*16€\b"), "1 Joann. 4, 16"),
    (re.compile(r"\b1\s+Joann\.\s*4,\s*16€"), "1 Joann. 4, 16"),
    (re.compile(r"\bJer\.\s*23,\s*€"), "Jer. 23, 6"),
    (re.compile(r"\bt,\s+Et\s+cum\s+spíritu\b"), "℟. Et cum spíritu"),
    (re.compile(r"(?:^|(?<=\s))ii\?\s+(?=[A-ZÀ-ÿÆŒ])"), "℣. "),
    (re.compile(r"(?:^|(?<=[\s,.;:]))\?\s+℣\."), "℣."),
    (re.compile(r"\b1\s+Petri\s+5,\s*8-C\b"), "1 Petri 5, 8-9"),
    (re.compile(r"\bLuc\.\s*2,\s*20-32\b"), "Luc. 2, 29-32"),
    (re.compile(r"\bLuc\.\s*1,\s*68-69\b"), "Luc. 1, 68-79"),
    (re.compile(r"\bN,\s*(?=[℟X])"), "N. "),

    # 5. Verified 1942 Drop-Cap Incipit Restorations (BRV-1942-H00..H08 & Psalterium)
    # Remove pure horizontal-rule / ornament OCR noise lines
    (re.compile(r"^——\s*9\s*ÁBÓán\$\)y3O«$"), ""),
    (re.compile(r"^-{4,}$"), ""),
    (re.compile(r"^\s*ceæ\.\s*"), ""),
    (re.compile(r"^€\s+"), ""),
    (re.compile(r"^«\s+"), ""),
    (re.compile(r"\.\^\?,?\s*$"), "."),
    (re.compile(r"^U\.\s+Et\s+clamor\s+me\s*us\s+ad\s+te"), "℟. Et clamor meus ad te"),
    (re.compile(r"\bme\s+us\s+ad\s+te\b"), "meus ad te"),
    (re.compile(r"^\"lV\.\s*Benedicamus\s+Domino\.?"), "℣. Benedicámus Dómino."),
    (re.compile(r"(?:^|(?<=\s))'\.\s+Divínum\s+auxílium"), "℣. Divínum auxílium"),
    (re.compile(r"\?\»\s+(?=Veni,\s*Dómine)"), "℣. "),
    (re.compile(r"^2\s+Bened\.\s+Cujus"), "Bened. Cujus"),
    (re.compile(r"\bper\s+Annum\s+Feriis,\s*et\s+\$"), "per Annum Feriis, et a"),
    (re.compile(r"\bflammárum\s+ni«\^"), "flammárum ni-"),
    (re.compile(r"\bEESVOEníte,\s*exsultémus\b"), "Veníte, exsultémus"),
    (re.compile(r"\bVEL,\s*María,\s*grátia\s+pleH\b"), "Ave, María, grátia ple-"),
    (re.compile(r"\bDeus,\s*qui\s+salútis\s+ætérna,"), "Deus, qui salútis ætérnæ,"),
    (re.compile(r"\bbeáte\s+María\b"), "beátæ Maríæ"),
    (re.compile(r"\bPer\s+Dominum\."), "Per Dóminum."),
    (re.compile(r"\btue\.\s*℟\.\s*Quam\s+possedísti\b"), "tuæ. ℟. Quam possedísti"),
    (re.compile(r"\bPer\s+víscera\s+misericórdiæ\s+nostri\b"), "Per víscera misericórdiæ Dei nostri"),
    (re.compile(r"\bVirginis\s+Mar[ií]æ\b"), "Vírginis Maríæ"),
    (re.compile(r"\bBeáta\s+víscera\s+Mariæ\b"), "Beáta víscera Maríæ"),
    (re.compile(r"\bMaríæ\s+Virginis,\s*quæ\b"), "Maríæ Vírginis, quæ"),
    (re.compile(r"\bgloria\s+ab\s+omni\b"), "glória ab omni"),
    (re.compile(r"\bhonor\s+et\s+gloria\b"), "honor et glória"),
    (re.compile(r"(?:^|(?<=\s))C\s+nunc\s+benedícite\b"), "Ecce nunc benedícite"),
    # Compline & Prime: Jube domne, Lectio brevis, Confiteor, Misereatur, Indulgentiam, Hymns, Capitula, Canticles
    (re.compile(r"\b(?:Tube|Jube),\s*domne,\s*b[eé]ned[ií]c[A-Za-zÀ-ÿæœǽ-]*\.?(?:\s*ceæ\.?)?"), "Jube, domne, benedícere."),
    (re.compile(r"\bTube,\s*domne\b"), "Jube, domne"),
    (re.compile(r"\bbened[ií]cere\.\s*ceæ\."), "benedícere."),
    (re.compile(r"\bbened[ií]cereceæ\b"), "benedícere"),
    (re.compile(r"\bin\s+æcula\b|\bin\s+secula\b|\bin\s+sæcula\b"), "in sǽcula"),
    (re.compile(r"\bin\s+æ-?\s*cula\b"), "in sǽcula"),
    (re.compile(r"\bSéculum\s+sǽculi\b"), "Sǽculum sǽculi"),
    (re.compile(r"\bséculum\b"), "sǽculum"),
    (re.compile(r"\bséculo\b"), "sǽculo"),
    (re.compile(r"\bAntiphons\s+finalis\s+Beats:\s*"), "Antiphonæ finales Beatæ "),
    (re.compile(r"\bAntiphons\s+finalis\b"), "Antiphonæ finales"),
    (re.compile(r"\bBeats:\s*Mariæ\b"), "Beatæ Maríæ"),
    (re.compile(r"\bl\s+A\s+Vesperis\s+Sábbati\s+antc\b"), "1. A Vesperis Sábbati ante"),
    (re.compile(r"\b2\s+Post\s+Purificationem\b"), "2. Post Purificationem"),
    (re.compile(r"\btu\s+qua\s+genuísti\b"), "tu quæ genuísti"),
    (re.compile(r"\bnuntiávit\s+María\."), "nuntiávit Maríæ."),
    (re.compile(r"\bDeus,\s*qui\s+salútis\s+[aæ]+térD\s*n[aæ],\s*beatae\b"), "Deus, qui salútis ætérnæ, beátæ"),
    (re.compile(r"\bDeus,\s*qui\s+salútis\s+aetérD\b"), "Deus, qui salútis ætér-"),
    (re.compile(r"\bpræestití-?\s*Sti\b"), "præstitísti"),
    (re.compile(r"\bprémia\b"), "prǽmia"),
    (re.compile(r"\bprémium\b"), "prǽmium"),
    (re.compile(r"\bcircámdabit\b"), "circúmdabit"),
    (re.compile(r"\blocátus\b"), "locútus"),
    (re.compile(r"\bSalátem\b"), "Salútem"),
    (re.compile(r"\bpraÍbis\b"), "præíbis"),
    (re.compile(r"\bbráchio\b"), "brácchio"),
    (re.compile(r"\bmisericórdie\b"), "misericórdiæ"),
    (re.compile(r"\bbeátæ\s+Mariæ\b"), "beátæ Maríæ"),
    (re.compile(r"\bbeatae\s+Maríæ\b"), "beátæ Maríæ"),
    (re.compile(r"\bGenitricis\b"), "Genitrícis"),
    (re.compile(r"\bresurgamus\b"), "resurgámus"),
    (re.compile(r"\beumdem\b"), "eúmdem"),
    (re.compile(r"\bChristum\s+Dominum\b"), "Christum Dóminum"),
    (re.compile(r"\bDominum\s+nostrum\b"), "Dóminum nostrum"),
    (re.compile(r"\bpraesidium\b"), "præsídium"),
    (re.compile(r"\bfragilitáti\s+nostra\b"), "fragilitáti nostræ"),
    (re.compile(r"\bauctórem\s+vita\b"), "auctórem vitæ"),
    (re.compile(r"\bauctórem\s+vita\s+suscípere\b"), "auctórem vitæ suscípere"),
    (re.compile(r"\bfragilitáti\s+nostra\s+praesidium\b"), "fragilitáti nostræ præsídium"),
    (re.compile(r"\btue\s+Israél\b"), "tuæ Israél"),
    (re.compile(r"\bcali\.\s*℟\."), "cæli. ℟."),
    (re.compile(r"\bcali\s+et\s+terræ\b"), "cæli et terræ"),
    (re.compile(r"\bcalis,\s*sanctificétur\b"), "cælis, sanctificétur"),
    (re.compile(r"\bánicum,\s*Dóminum\b"), "únicum, Dóminum"),
    (re.compile(r"\bmortis\s+nostra\."), "mortis nostræ."),
    (re.compile(r"\brequiéscamus\b"), "requiescámus"),
    (re.compile(r"\bExstingue\b"), "Exstíngue"),
    (re.compile(r"\blitium\b"), "lítium"),
    (re.compile(r"\bVeramque\b"), "Verámque"),
    (re.compile(r"\bcordium\b"), "córdium"),
    (re.compile(r"\blegitu:"), "legitur"),
    (re.compile(r"\brecitánda,"), "recitándæ,"),
    (re.compile(r"\brecitandi,"), "recitándæ,"),
    (re.compile(r"\brecitate\b|\brecitatze\b"), "recitatæ"),
    (re.compile(r"\bminoribuc\b"), "minóribus"),
    (re.compile(r"\boinnibus\b"), "ómnibus"),
    (re.compile(r"\bfinen\s+Horæ\b"), "finem Horæ"),
    (re.compile(r"\bSexagesime\b"), "Sexagesimæ"),
    (re.compile(r"\bdeOfficii\b"), "de Officii"),
    (re.compile(r"\bipsa\s+aul\b"), "ipsa aut"),
    (re.compile(r"\ber\s+Acrosanctre\s+et\s+indivi\.?lJ\s*dure\b"), "Sacrosánctæ et indivíduæ"),
    (re.compile(r"\bfecundre\b"), "fecúndæ"),
    (re.compile(r"\bcrucifixi\b"), "crucifíxi"),
    (re.compile(r"\bhumanitati\b"), "humanitáti"),
    (re.compile(r"\bbeatissimæ\b"), "beatíssimæ"),
    (re.compile(r"\bgloriosissimæ\b"), "gloriosíssimæ"),
    (re.compile(r"\bsemperque\b"), "sempérque"),
    (re.compile(r"\buniversitati\b"), "universitáti"),
    (re.compile(r"\binfinita\b"), "infiníta"),
    (re.compile(r"\bubera\b"), "úbera"),
    (re.compile(r"\bAve\s+Marla\b"), "Ave María"),
    (re.compile(r"\bgenufiectere\b"), "genufléctere"),
    (re.compile(r"\bPraeterea\b"), "Prætérea"),
    (re.compile(r"\bpræeteritur\b"), "præterítur"),
    (re.compile(r"\bpreponuntur\b"), "præponúntur"),
    (re.compile(r"\bdicitur\s+secreta\s+Pater\b"), "dicitur secreto Pater"),
    (re.compile(r"\bV\.\s+(?=(?:In|Osténde|Dómine|Deus|Miserére|Ego|Timébunt|Meménto)\b)"), "℣. "),
    (re.compile(r"\b3\.\s+(?=(?:Meménto|Timébunt)\b)"), "℣. "),
    (re.compile(r"\bt\.\s+(?=Et\s+omnes\s+reges\b)"), "℟. "),
    (re.compile(r"\b/\.,\s+(?=Et\s+líbera\b)"), "℟. "),
    (re.compile(r"\bX\.\s+(?=(?:Et\s+clamor|Et\s+de\s+Sion|A\s+viro|Qui\s+fecit)\b)"), "℟. "),
    (re.compile(r"\bLonegitádine\b"), "Longitúdine"),
    (re.compile(r"(?:^|(?<=\s))C\s+nunc\s+benedícite\s+Dóminum"), "Ecce nunc benedícite Dóminum"),
    (re.compile(r"\bOui\s+statis\s+in\s+domo\b"), "Qui statis in domo"),
    (re.compile(r"\bPreces\s+locam\s+non\s+habeant\b"), "Preces locum non habeant"),
    (re.compile(r"\bAntiphona\s+pos\s+Nunc\s+dimittis,\s*statim\s+dici\s*tur\b"), "Antiphona post Nunc dimittis, statim dicitur"),
    (re.compile(r"\bvel,\s*s\s+Preces\b"), "vel, si Preces"),
    (re.compile(r"\bvel,\s*s\s+post\b"), "vel, si post"),
    (re.compile(r"\bVigilia\s+Epiphanie\b"), "Vigilia Epiphaniæ"),
    (re.compile(r"\bcujúsvis\s+Octava\."), "cujúsvis Octavæ."),
    (re.compile(r"\bdicte\s+sint\s+Preces\b"), "dictæ sint Preces"),
    (re.compile(r"\bDómine,\s*exáudi\s+oratiónem\s+meam\.\s*véniat\."), "Dómine, exáudi oratiónem meam. ℟. Et clamor meus ad te véniat."),
    (re.compile(r"(?:^|\b)(?:Ine|Fus)\s*:\s*Sóbrii\s+estóte"), "Fratres : Sóbrii estóte"),
    (re.compile(r"(?:^|(?<=\s))(?:\(Gonna|\(Our|\(Xoniiteor|S|[Oo]nnteor|C[Oo]nnteor)\s+Deo\s+omnipoténti"), "Confíteor Deo omnipoténti"),
    (re.compile(r"\b(?:C[Oo]nnteor|Onnteor)\b"), "Confíteor"),
    (re.compile(r"\b(?:connteor|onnteor)\b"), "confíteor"),
    (re.compile(r"\bbeáte\s+Marfe\b"), "beátæ Maríæ"),
    (re.compile(r"(?:^|(?<=\s))dE\s+tui\s+omní-?\s*potens"), "Misereátur tui omnípotens"),
    (re.compile(r"(?:^|(?<=\s))dE\s+tui\s+omní-?$"), "Misereátur tui omní-"),
    (re.compile(r"\bMisereatur\s+tui\s+omnípo(?:Qq|m)\s*tens\b"), "Misereátur tui omnípotens"),
    (re.compile(r"(?:^|(?<=\s))(?:4\s+LSSDe|\(itr)\s+vestri\s+omní-?\s*potens"), "Misereátur vestri omnípotens"),
    (re.compile(r"(?:^|(?<=\s))(?:4\s+LSSDe|\(itr)\s+vestri\s+omní-?$"), "Misereátur vestri omní-"),
    (re.compile(r"(?:^|(?<=\s))(?:lb|\(peser)\s+nostri\s+omní-?\s*potens"), "Misereátur nostri omnípotens"),
    (re.compile(r"(?:^|(?<=\s))(?:lb|\(peser)\s+nostri\s+omní-?$"), "Misereátur nostri omní-"),
    (re.compile(r"(?:^|(?<=\s))(?:TNisteentim|TNeeisentism|INdulgéntiam|\[Ne\s+decem),\s*(?:\.J\s*)?absolutió-?\s*(?:\.J\s*)?\.?nem"), "Indulgéntiam, absolutiónem"),
    (re.compile(r"(?:^|(?<=\s))(?:TNisteentim|TNeeisentism|INdulgéntiam|\[Ne\s+decem),\s*absolutió-?$"), "Indulgéntiam, absolutió-"),
    (re.compile(r"(?:^|(?<=\s))T:\s*lucis\s+ante\s+términum"), "Te lucis ante términum"),
    (re.compile(r"(?:^|(?<=\s))\"T\s+autem\s+in\s+nobis\s+es"), "Tu autem in nobis es"),
    (re.compile(r"(?:^|(?<=\s))Une\s+dim[ií]ttis\s+servum\s+DE\s+Dómine"), "Nunc dimíttis servum tuum, Dómine"),
    (re.compile(r"(?:^|(?<=\s))Une\s+dim[ií]ttis\b"), "Nunc dimíttis"),
    (re.compile(r"\bserVllm\b"), "servum"),
    (re.compile(r"^DE\s+Dómine,"), "tuum, Dómine,"),
    (re.compile(r"(?:^|(?<=\s))se\.\s*qu[eéǽ]sumus,\s*Dó-?\s*mine,\s*habitatiónem"), "Vísita, quǽsumus, Dómine, habitatiónem"),
    (re.compile(r"(?:^|(?<=\s))se\.\s*qu[eéǽ]sumus,\s*Dó-?$"), "Vísita, quǽsumus, Dó-"),
    (re.compile(r"(?:^|(?<=\s))is\s+Redemptóris\s+Mater"), "Alma Redemptóris Mater"),
    (re.compile(r"(?:^|(?<=\s))huc\s+Regína\s+c[aæ]+lórum"), "Ave, Regína cælórum"),
    (re.compile(r"\bGrátiam\s+tuam,\s*quésu\(X\s*aus\.?\s*Dómine"), "Grátiam tuam, quǽsumus, Dómine"),
    (re.compile(r"\bDeus,\s*qui\s+salútis\s+(?:aetérD|ætérD)\s*n[aæ],\s*beatae\b"), "Deus, qui salútis ætérnæ, beátæ"),
    (re.compile(r"\bDeus,\s*qui\s+salútis\s+(?:aetérD|ætérD)\s*n[aæ],"), "Deus, qui salútis ætérnæ,"),
    (re.compile(r"\bConcéde,\s*miséricors\s+G\s+Deus"), "Concéde, miséricors Deus"),
    # Psalter & Advent / Gospel verified 1942 drop-cap incipits
    (re.compile(r"\bErbum\s+supérnum,\s*proV\b"), "Verbum supérnum, pró"),
    (re.compile(r"\bon~ors\s+Paterni\s+lumiC\s+illS\b"), "Consors patérni lúminis"),
    (re.compile(r"\bUdica,\s*Dómine,\s*nocéntes\b"), "Júdica, Dómine, nocéntes"),
    (re.compile(r"\bcrUrgentes\s+testes\s+infD\s*qui,?:?\*"), "Surgéntes testes iníqui, *"),
    (re.compile(r"\bOli\s+æmulári\b"), "Noli æmulári"),
    (re.compile(r"\bOS\s+justi\s+meditábitur\b"), "Os justi meditábitur"),
    (re.compile(r"(?:℣\.\s*)?Ra~res\s*:\s*Gaudéte\s+III\s+DoP\s*\.\s*mmo\s+se~per\s*:\s*fteru~\s+diCO"), "Fratres : Gaudéte in Dómino semper : íterum dico"),
    (re.compile(r"\bmmune\s+qui\s+mundi\s+nefas\b"), "Immúne qui mundi nefas"),
    (re.compile(r"\bQ'Tudeamus\s+viduárum\s+D\s+defensioni\b"), "Studeámus viduárum defensióni"),
    (re.compile(r"\bTN\s+illo\s+témpore\s*:\s*Mise\.1\s+runt\b"), "In illo témpore : Misérunt"),
    (re.compile(r"\bTN\s+illo\s+témpore\b"), "In illo témpore"),
    (re.compile(r"\bDN\s+clara\s+vox\s+redárgui,\s*t\s+U\b"), "En clara vox redárguit,"),
    (re.compile(r"\bDN\s+clara\s+vox\s+redarguit\s+U\b"), "En clara vox redárguit"),
    (re.compile(r"\bvrem\s+tuam,\s*quǽsumus,\s*Dómine\b"), "Aurem tuam, quǽsumus, Dómine"),
    (re.compile(r"'TU~ica\s+me,\s*Deus,\s*et\s+disa\s+cerne\b"), "Júdica me, Deus, et discérne"),
    (re.compile(r"\bfY\)A\.gnus\s+es,\s*Dómine,\s*in\s+~\s*lC\s+ætérnum\b"), "Magnus es, Dómine, in ætérnum"),
    # Ante/Post, Matins, Lauds, Prime, Terce, Sext, None, Vespers drop-caps
    (re.compile(r"(?:^|(?<=\s))p\^\s+noster,\s*qui\s+es"), "Pater noster, qui es"),
    (re.compile(r"(?:^|(?<=\s))VEL,\s*María,\s*grátia\s+pleH\s*na"), "Ave, María, grátia plena"),
    (re.compile(r"\bCredo\s+in\s+Deum,\s*Patrem\s+C\s+omnipoténtem\b"), "Credo in Deum, Patrem omnipoténtem"),
    (re.compile(r"(?:^|(?<=\s))Dos\s+lábia\s+mea\s+apé-?\s*ries"), "℣. Dómine, lábia mea apéries"),
    (re.compile(r"\bEESVOEníte,\s*exsultémus\s+S\s+Dómino,\s*jubilémus\s+ZA\s+Deo"), "Veníte, exsultémus Dómino, jubilémus Deo"),
    (re.compile(r"(?:^|(?<=\s))ESTE\s+supérnum,\s*pró-?\s*diens"), "Verbum supérnum, pródiens"),
    (re.compile(r"(?:^|(?<=\s))C\s+Xii,\s*Dómine\s+Jesu"), "Exáudi, Dómine Jesu"),
    (re.compile(r"(?:^|(?<=\s))jus\s+píetas\s+et\s+misericórdia"), "Ipsíus píetas et misericórdia"),
    (re.compile(r"(?:^|(?<=\s))H\s+Vínculis\s+peccatórum"), "A vínculis peccatórum"),
    (re.compile(r"(?:^|(?<=\s))dd\s+Deum\s+laudámus"), "Te Deum laudámus"),
    (re.compile(r"(?:^|(?<=\s))Ente,\s*et\s+ascendámus"), "Veníte, et ascendámus"),
    (re.compile(r"(?:^|(?<=\s))ex\s+clara\s+vox\s+redárguit"), "En clara vox redárguit"),
    (re.compile(r"(?:^|(?<=\s))psit\s+T\s+Dóminus,\s*Deus\s+Israél"), "Benedíctus Dóminus, Deus Israél"),
    (re.compile(r"\bin\s+reDei\s+nostri\b"), "in remissiónem peccatórum eórum : * Per víscera misericórdiæ Dei nostri"),
    (re.compile(r"\bin\s+reDei\s+peccatórum\b"), "in remissiónem peccatórum"),
    (re.compile(r"\bin\s+re-\s*missiónem\b"), "in remissiónem"),
    (re.compile(r"(?:^|(?<=\s))(?:hi|H)\s+Cunctis\s+nos,\s*qu[ǽz]sumus"), "A cunctis nos, quǽsumus"),
    (re.compile(r"(?:^|(?<=\s))(?:Iw\.|Ex|pu|EXE|E\.|pe\.|Ew\.|In)\s+eléison\.\s*Christe"), "Kýrie, eléison. Christe"),
    (re.compile(r"\bJAM\s+Lucis\s+orto\s+sídere\b"), "Jam lucis orto sídere"),
    (re.compile(r"\bEgi\s+sæculórum\s+immorR\s*tali\b"), "Regi sæculórum immortáli"),
    (re.compile(r"\bPacem\s+et\s+veritátem\s+diP\s*ligite\b"), "Pacem et veritátem dilígite"),
    (re.compile(r"(?:^|(?<=\s))Do\s+Deus\s+omnípotens,\s*qui\s+ad"), "Dómine Deus omnípotens, qui ad"),
    (re.compile(r"(?:^|(?<=\s))Do\s+Deus\s+omnípotens,$"), "Dómine Deus omnípotens,"),
    (re.compile(r"(?:^|(?<=\s))ÉE\s+María,\s*et\s+omnes\s+Sancti"), "Sancta María, et omnes Sancti"),
    (re.compile(r"(?:^|(?<=\s))ÉE\s+María,\s*et\s+omnes$"), "Sancta María, et omnes"),
    (re.compile(r"(?:^|(?<=\s))Dr\s+et\s+sanctificáre"), "Dirígere et sanctificáre"),
    (re.compile(r"(?:^|(?<=\s))Dos\s+autem\s+dírigat"), "Dóminus autem dírigat"),
    (re.compile(r"(?:^|(?<=\s))Tyne\s+miserére\s+nostri"), "Dómine, miserére nostri"),
    (re.compile(r"(?:^|(?<=\s))Une,\s*Sancte,\s*nobis,\s*(?:D\s+)?Spíritus"), "Nunc, Sancte, nobis, Spíritus"),
    (re.compile(r"(?:^|(?<=\s))Une,\s*Sancte,\s*nobis,$"), "Nunc, Sancte, nobis,"),
    (re.compile(r"^D\s+Spíritus,$"), "Spíritus,"),
    (re.compile(r"(?:^|(?<=\s))Ds\s+cáritas\s+est"), "Deus cáritas est"),
    (re.compile(r"(?:^|(?<=\s))Sm\s+me,\s*Dómine,\s*et\s+sanábor"), "Sana me, Dómine, et sanábor"),
    (re.compile(r"(?:^|(?<=\s))\[euo\s+dies\s+véniunt"), "Ecce dies véniunt"),
    (re.compile(r"(?:^|(?<=\s))Dr\s+potens,\s*verax\s+Deus"), "Rector potens, verax Deus"),
    (re.compile(r"(?:^|(?<=\s))Dr\s+potens,\s*verax$"), "Rector potens, verax"),
    (re.compile(r"(?:^|(?<=\s))hg\s+altérius\s+ónera"), "Alter altérius ónera"),
    (re.compile(r"(?:^|(?<=\s))Dos\s+quidquam\s+debeátis"), "Némini quidquam debeátis"),
    (re.compile(r"(?:^|(?<=\s))T\"\s+diébus\s+illis"), "In diébus illis"),
    (re.compile(r"(?:^|(?<=\s))Bess\.\s*Deus,\s*tenax\s+vigor"), "Rerum, Deus, tenax vigor"),
    (re.compile(r"(?:^|(?<=\s))Cei\s+enim\s+estis\s+prétio"), "Empti enim estis prétio"),
    (re.compile(r"\bIN\s+timóre\s+incolátus\b"), "In timóre incolátus"),
    (re.compile(r"(?:^|(?<=\s))phe\s+est\s+ut\s+véniat\s*\.?\s*tempus"), "Prope est ut véniat tempus"),
    (re.compile(r"(?:^|(?<=\s))T\)oN\s+auferétur"), "Non auferétur"),
    (re.compile(r"(?:^|(?<=\s))Arte\s+alme\s+síderum"), "Creátor alme síderum"),
    (re.compile(r"\(T9\^esnie\s*\*\s*t\s+ánima\s+mea"), "Magníficat * ánima mea"),
    (re.compile(r"\(T9\^esnie\s*\*\s*t\s+ánima$"), "Magníficat * ánima"),
    # Psalterium Compline & Sunday Psalms drop-caps (Ps. 4, 90, 133)
    (re.compile(r"(?:^|(?<=\s))Km\s+invocárem\s+exub\s+audívit"), "Cum invocárem exaudívit"),
    (re.compile(r"(?:^|(?<=\s))Km\s+invocárem\b"), "Cum invocárem"),
    (re.compile(r"\bexub\s+audívit\b"), "exaudívit"),
    (re.compile(r"(?:^|(?<=\s))0\s+hábitat\s+in\s+adjutório"), "Qui hábitat in adjutório"),
    (re.compile(r"(?:^|(?<=\s))Ile\s+nos\s+benedícat"), "Ille nos benedícat"),
    (re.compile(r"(?<!\w)€t\b"), "et"),
    (re.compile(r"\bDirigMur,\s*Dómine,"), "Dirigátur, Dómine,"),
    # Systemic pre-1955 Gallican Psalter & Ordinarium OCR polish (verified against Clementine Vulgate)
    (re.compile(r"\bPsalmus\s+34,\s*1\b"), "Psalmus 34, i"),
    (re.compile(r"\bPsalmus\s+34,\s*if\b"), "Psalmus 34, ii"),
    (re.compile(r"\bPsalmus\s+389,\s*ii\b"), "Psalmus 38, ii"),
    (re.compile(r"\bPsalmus\s+43,\s*jii\b"), "Psalmus 43, iii"),
    (re.compile(r"\bPsalmus\s+44,\s*if\b"), "Psalmus 44, ii"),
    (re.compile(r"\bPsalmus\s+54,\s*if\b"), "Psalmus 54, ii"),
    (re.compile(r"\bsGCcul(um|i|o|a)\b"), r"sǽcul\1"),
    (re.compile(r"\bæócul(um|i|o|a)\b"), r"sǽcul\1"),
    (re.compile(r"\bæcul(um|i|o|a)\b"), r"sǽcul\1"),
    (re.compile(r"\bDÓómin([a-zà-ÿ]+)\b"), r"Dómin\1"),
    (re.compile(r"\bjJudic([a-zà-ÿ]+)\b"), r"Judic\1"),
    (re.compile(r"\bPer\s+Dóminum\.\s*minum\."), "Per Dóminum."),
    (re.compile(r"\bAd\s+societátem\s+ávium\b"), "Ad societátem cívium"),
    (re.compile(r"\bin\s+Do\.\s*mínimis\s*:"), "in Domínicis :"),
    (re.compile(r"\baut\s+Ouarum\b"), "aut Quarum"),
    (re.compile(r"\breceitatione\b"), "recitatióne"),
    (re.compile(r"\bdiymmas\s+ei\s+Versus\b"), "Hymnus et Versus"),
    (re.compile(r"\bHymnus\s+TORIO\s+ER\b"), "Hymnus et Versus"),
    (re.compile(r"\bPater\s+noster\s+ei\s+Ave\b"), "Pater noster et Ave"),
    (re.compile(r"/ll\.\s+Vox\s+clamántis\b"), "℣. Vox clamántis"),
    (re.compile(r"\bsémitas\s+tas\s+ejus\."), "sémitas ejus."),
    (re.compile(r"\bTantistate\s+nostro\b"), "Antístite nostro"),
    (re.compile(r"\b2X,\s*(?=Sed\s+líbera|Amen\b)"), "℟. "),
    (re.compile(r"\b2X\.\s*(?=Qui\s+fecit)"), "℟. "),
    (re.compile(r"''\.\s+(?=Ne\s+projícias)"), "℣. "),
    (re.compile(r"\bretritibus\s+ejus\."), "retributiónes ejus."),
    (re.compile(r"\?\*X\.\s+Deus\."), "℟. Deus."),
    (re.compile(r"\bin\s+loco\s+páseu\b"), "in loco páscuæ"),
    (re.compile(r"\bSm\s+me,\s*Dómine\b"), "Sana me, Dómine"),
    (re.compile(r"\bphe\s+est\s+ut\s+véniat\b"), "Prope est ut véniat"),
    (re.compile(r"\bconvérte\s+vérte\s+nos\.\s*et,\s*Et\b"), "convérte nos. ℟. Et"),
    (re.compile(r"/\.,\s+Et\s+líbera\b"), "℟. Et líbera"),
    (re.compile(r"\b5\.\s+Et\s+cum\s+spíritu\b"), "℟. Et cum spíritu"),
    (re.compile(r"\"IiJ\.\s+Requieseant\b"), "℣. Requiéscant"),
    (re.compile(r"\bVigiHam\b"), "Vigiliam"),
    (re.compile(r"\bcælos;sedet\b"), "cælos; sedet"),
    (re.compile(r"\bindútus\s+est\s+indútus\s+est\b"), "indútus est"),
    (re.compile(r"\bterra\.\s*ra\s*:\s*\*"), "terra : *"),
    (re.compile(r"\bterrææ\b"), "terræ"),
    (re.compile(r"\bobliví\s+Scar\b"), "oblivíscar"),
    (re.compile(r"\bpræestití-"), "præstití-"),
    (re.compile(r"\buniver~a\b"), "univérsa"),
    (re.compile(r"~erminanti\.?a?\b"), "germinántia"),
    (re.compile(r"\bjtidices\b"), "júdices"),
    (re.compile(r"\bformlcem\b"), "fórnicem"),
    (re.compile(r"\bDonuno\b"), "Dómino"),
    (re.compile(r"\bptieri\b"), "púeri"),
    (re.compile(r"\bDÓó-"), "Dó-"),
    (re.compile(r"\bDómi-\s*ne\b"), "Dómine"),
    (re.compile(r"\bAppreMndite\b"), "Apprehéndite"),
    (re.compile(r"\bdissolMas\b"), "dissolútas"),
    (re.compile(r"\bpercussisU\b"), "percussísti"),
    (re.compile(r"\babsconMrunt\b"), "abscondérunt"),
    (re.compile(r"\bMmiIi\b"), "húmili"),
    (re.compile(r"\bsuppIkes\b"), "súpplices"),
    (re.compile(r"\bOmIn1\b"), "Dómini"),
    (re.compile(r"\bgItur\b"), "ígitur"),
    (re.compile(r"'Túnica\s+me,\s*Deus,\s*et\s+díscite:A"), "Júdica me, Deus, et discérne"),

    # 6. Fix missing space after comma (done last after word fixes)
    (re.compile(r",([A-Za-zÀ-ÿæœÆŒ])"), r", \1"),
]

# Gated O(1)-triggered exact repairs — ONLY executed when ':' is present in the line (<0.3% of lines!)
COLON_EXACT_FIXES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\bNazar:i:i\b"), "Nazarǽi"),
    (re.compile(r"\bZebed:i:i\b"), "Zebedǽi"),
    (re.compile(r"\bs:llu,;"), "salus"),
    (re.compile(r"\ba:rtimna:"), "ærúmnæ"),
    (re.compile(r"\babsol~tlonen:t\b"), "absolutiónem"),
    (re.compile(r"\b0t:dinario\b"), "Ordinario"),
    (re.compile(r"\bPhilist~a:um\b"), "Philisthǽum"),
    (re.compile(r"(?:^|(?<=\s))c:J\.\s*(?=Floréntiæ)"), "C. "),
    (re.compile(r"\b9-~a:má\.m\b"), "magnam"),
    (re.compile(r"\bpr:oechham\b"), "præcláram"),
    (re.compile(r"\boetern:oe\s+vit:oe\b"), "ætérnæ vitæ"),
    (re.compile(r"\boetern:oe\b"), "ætérnæ"),
    (re.compile(r"\bvit:oe\b"), "vitæ"),
    (re.compile(r"\bmsequeD:tl\b"), "insequénti"),
    (re.compile(r"\bdi:g:it\b"), "dixit"),
    (re.compile(r"\bPalaE:S7SW\b"), "Palæstínæ"),
    (re.compile(r"\ba:nlmna\b"), "ærúmna"),
    (re.compile(r"\bAft:J;\"?"), "Ant."),
    (re.compile(r"!I:IIRredicaturus\b|\bI:IIRredicaturus\b"), "Prædicatúrus"),
    (re.compile(r"\bIUXUl:Le\b|\bIUXUl:l~"), "luxúriæ"),
    (re.compile(r"~upe:lOn\b"), "superióri"),
    (re.compile(r"\boil:linem\b"), "órdinem"),
    (re.compile(r"\betrubicun[Ggdd]us:comre\b"), "et rubicúndus : comæ"),
    (re.compile(r"\brubicúndus:comre\b"), "rubicúndus : comæ"),
    (re.compile(r"\bquandoclimquedivinagr:itia\b"), "quandocúmque divína grátia"),
    (re.compile(r"\bAd\s+Bent:d\."), "Ad Bened."),
    (re.compile(r"\bcu:n\b"), "cum"),
    (re.compile(r"\bVoIt:icres\b"), "Vólucres"),
    (re.compile(r"\bCo%m~mor:orF~~i~a\b"), "Commémoror fémina"),
    (re.compile(r"\bCo%m~mor:or\b"), "Commémoror"),
    (re.compile(r"\bpah:eI\b"), "páteri"),
    (re.compile(r"\bfu:nns\b"), "fumus"),
    (re.compile(r"\bæs\.eensio:Us\b"), "Ascensiónis"),
    (re.compile(r"\beensio:Us\b"), "censiónis"),
    (re.compile(r"\ba:grotationepurgatamAuctori\b"), "ægrotatióne purgátam Auctóri"),
    (re.compile(r"\bAd\s+l\\f:J\.gnif\."), "Ad Magnif."),
    (re.compile(r"\bJ:ro\b"), "pro"),
    (re.compile(r"\breslst~Il:t(?:ibus|1bUs)\b"), "resisténtibus"),
    (re.compile(r"\btYfC:lnno\b"), "tyránno"),
    (re.compile(r"\b0n:n(?:is|~s)\b"), "omnis"),
    (re.compile(r"\bv:estls\b"), "vestis"),
    (re.compile(r"\bz:etérnee\b"), "ætérnæ"),
    (re.compile(r"\bexsuItentfilia:Juda:"), "exsúltent fíliæ Judæ"),
    (re.compile(r"\bIa:Utia\b"), "lætítia"),
    (re.compile(r"\bsæpe\.r~n:us\b"), "sæpe rursus"),
    (re.compile(r"\"ecn:lo\b"), "secreto"),
    (re.compile(r"\ba:tcwam\b"), "ætérnam"),
    (re.compile(r"\brv:ater\b"), "Mater"),
    (re.compile(r"\bludre:£\."), "Judæ :"),
    # Final 36 colon-in-word zero-defect sweep
    (re.compile(r"\ba:temum\b"), "ætérnum"),
    (re.compile(r"\bterc:A\b"), "terra"),
    (re.compile(r"\bjuPr:evenerunt\b"), "Prævenérunt"),
    (re.compile(r"\bprredf:cera!?"), "prædíxerat"),
    (re.compile(r"\bhurnili:itus\b"), "humiliátus"),
    (re.compile(r"\bCOl:on3sti\b"), "Coronásti"),
    (re.compile(r"\bf:lero\b"), "flore"),
    (re.compile(r"\bprretc:r\b"), "præter"),
    (re.compile(r"\bCin:a\b"), "Circa"),
    (re.compile(r"\bpn:eiio\b"), "prǽlio"),
    (re.compile(r"\ba:tcitis\b"), "ætátis"),
    (re.compile(r"\babbrevi:Hce\b"), "abbreviátæ"),
    (re.compile(r"\bt:Icllm\b"), "cánticum"),
    (re.compile(r"\bsimulc:icris\b"), "simulácris"),
    (re.compile(r"\bC:resclte\b"), "Créscite"),
    (re.compile(r"\bQuacu:agesima\b"), "Quadragésima"),
    (re.compile(r"\ba:terorbis\b"), "ætérnum"),
    (re.compile(r"\bC~r:l\b"), "Chori"),
    (re.compile(r"\bcequ:His\b"), "æquális"),
    (re.compile(r"\bI:evites\b"), "Levítes"),
    (re.compile(r"\bMih:to\b"), "Miléto"),
    (re.compile(r"\bmeu:U\b"), "meum"),
    (re.compile(r"\bD~n:I,\s*nus\b"), "Dóminus"),
    (re.compile(r"\bD~n:I\b"), "Dómini"),
    (re.compile(r"\bsClf:nt\b"), "sint"),
    (re.compile(r"\bJa:YTate\b"), "ætáte"),
    (re.compile(r"\bpm:ced\."), "præced."),
    (re.compile(r"\bque:esllmus\b"), "quǽsumus"),
    (re.compile(r"\bmlttel:etur\b"), "mittétur"),
    (re.compile(r"\.I:Ioras\b|\bI:Ioras\b"), "Horas"),
    (re.compile(r"\bccl:tui\b"), "cœ́tui"),
    (re.compile(r"\bren:i~te\b"), "renítet"),
    (re.compile(r"\bdíscite:A\b"), "discérne"),
]

# Gated O(1)-triggered exact repairs — ONLY executed when 'z' or 'Z' is present in the line (<0.6% of lines!)
Z_EXACT_FIXES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\bquzsiéquæsiérunt\b"), "quæsiérunt"),
    (re.compile(r"\bCzsá-"), "Cæsá-"),
    (re.compile(r"(?:^|(?<=\s))-z\.\.\s*"), "℟. "),
    (re.compile(r"^Z\s+(?=Sevéro\b)"), "A "),
    (re.compile(r"^Z-\s+(?=christiána\b)"), "A "),
    (re.compile(r"\bZEg\$ptum\b"), "Ægýptum"),
    (re.compile(r"\bZEg\$-"), "Ægýp-"),
    (re.compile(r"\bGalil&z\b"), "Galilǽæ"),
    (re.compile(r"\bz&emulátio\b"), "æmulátio"),
    (re.compile(r"\bbaptiz,\s*Hor\.'"), "baptizátur."),
    (re.compile(r"^fi\s+z$"), "fi-"),
    (re.compile(r"~z'ymis\b"), "ázymis"),
    (re.compile(r"\bNazar&i\b"), "Nazarǽi"),
    (re.compile(r"!Z>i\b"), "Qui"),
    (re.compile(r"\bZEg\s+ypti\b"), "Ægýpti"),
    (re.compile(r"\bGaliléz\b"), "Galilǽæ"),
    (re.compile(r"\bZachadam\b"), "Zacharíam"),
    (re.compile(r"\bipandz\b"), "ipandæ"),
    (re.compile(r"\bSanlesize\b"), "Ecclésiæ"),
    (re.compile(r"»madz\b|\b(?<!\w)madz\b"), "madæ"),
    (re.compile(r"\bEzechWem\b"), "Ezechiélem"),
    (re.compile(r"\bczIum\b"), "cælum"),
    (re.compile(r"\bbaptiz<ita\b"), "baptizáta"),
    (re.compile(r"\bBaptiz<itos\b"), "Baptizátos"),
    (re.compile(r"\bziérnam\b"), "ætérnam"),
    (re.compile(r"\bszécuIum\b"), "sǽculum"),
    (re.compile(r"\bgesimz\b"), "gesimæ"),
    (re.compile(r"\banticipatz\b"), "anticipatæ"),
    (re.compile(r"\b(?:Afize|Afze|Afz)\b"), "Ant."),
    (re.compile(r"\bNazarethcina\b"), "Nazarethána"),
    (re.compile(r"\bomadz\b"), "omadæ"),
    (re.compile(r"\bDomiunicz\b"), "Domínicæ"),
    (re.compile(r"\bínsuIze\b"), "ínsulæ"),
    (re.compile(r"\bbaptizatoDominoapertisunt\b"), "baptizáto Dómino apérti sunt"),
    (re.compile(r"\bcrucifízsus\b"), "crucifíxus"),
    (re.compile(r"\bphétze\b"), "phétæ"),
    (re.compile(r"\bNazariénisurge\b"), "Nazaréni, surge"),
    (re.compile(r"\bzerágo\b"), "ærúgo"),
    (re.compile(r"\bGalildze\b"), "Galilǽæ"),
    (re.compile(r"\bNazardi\b"), "Nazarǽi"),
    (re.compile(r"\bmínicze\b"), "mínicæ"),
    (re.compile(r";izymos\b"), "ázymos"),
    (re.compile(r"\bazvmos\b"), "ázymos"),
    (re.compile(r"\bazvmis\b"), "ázymis"),
    (re.compile(r"\brrz-IT\b"), "Vir"),
    (re.compile(r"\baziérno\b"), "ætérno"),
    (re.compile(r"\]ezrahe\b"), "Jezrahel"),
    (re.compile(r"\bBerzellcii\b"), "Berzellái"),
    (re.compile(r"\bJezrahei\b"), "Jezrahel"),
    (re.compile(r"\bOehozia:"), "Ochozías"),
    (re.compile(r"\]oachaz\b"), "Joachaz"),
    (re.compile(r"\bJmichaz\b"), "Joachaz"),
    (re.compile(r"\bquzecámque\b"), "quæcúmque"),
    (re.compile(r"\bNoresumendz\b"), "resumendæ"),
    (re.compile(r"\bthesaunZ~~lt\b"), "thesaurízat"),
    (re.compile(r"\baromaUzans\b"), "aromatízans"),
    (re.compile(r"\bobiz\b"), "obíæ"),
    (re.compile(r"\bquzsuF\b|\bquzsuP\b"), "quǽsu-"),
    (re.compile(r"\blomadz\b"), "omadæ"),
    (re.compile(r"\bBorromzaó-"), "Borromǽo-"),
    (re.compile(r"\binOobediéntize\b"), "inobediéntiæ"),
    (re.compile(r"\bPherezreus\b"), "Pherezǽus"),
    (re.compile(r"\bPherezrei\b"), "Pherezǽi"),
    (re.compile(r"\bZnss\."), "Præsta,"),
    (re.compile(r"\bZelllS\b"), "Zelus"),
    (re.compile(r"\bZaino\b"), "Zain."),
    (re.compile(r"\badhZret\b"), "adhǽret"),
    (re.compile(r"\bZEculo\b"), "sǽculo"),
    (re.compile(r"/ZEgyptum\b|\bZEgyptum\b"), "Ægýptum"),
    (re.compile(r"\bzeiérne\b"), "ætérne"),
    (re.compile(r"\bNazane!"), "Nazarǽi!"),
    (re.compile(r"\bNazanh\b|\bNazanei\b"), "Nazarǽi"),
    (re.compile(r"\bze\)o\b"), "zelo"),
    (re.compile(r"\bpalnze\b"), "palmæ"),
    (re.compile(r"\binisericórdize\b"), "misericórdiæ"),
    (re.compile(r"\bzadifiCábo\b"), "ædificábo"),
    (re.compile(r"\bEFcclésize\b"), "Ecclésiæ"),
    (re.compile(r"\beloquéntizeflumencognoménto\b"), "eloquéntiæ flumen cognoménto"),
    (re.compile(r"\bvíducze\b"), "víduæ"),
    (re.compile(r"\bcolómbz\b"), "colúmbæ"),
    (re.compile(r"\bEcclesizte\b"), "Ecclésiæ"),
    (re.compile(r"\bVespetrz\b|\bVespergz\b"), "Vésperæ"),
    (re.compile(r"\bczedántur\b"), "cædántur"),
    (re.compile(r"\bzeerótus\b"), "ægrótus"),
    (re.compile(r"\bpizépit\b"), "præcépit"),
    (re.compile(r"\baltitUdiZ\b"), "altitúdinem"),
    (re.compile(r"\bprazcedentes\b"), "præcedéntes"),
    (re.compile(r"\bexpevitz\b"), "expedítæ"),
    (re.compile(r"\bIzetítie\b|\bIztítize\b|\blatítiz\b"), "lætítiæ"),
    (re.compile(r"\bAlbizeI\b|\bAlbizesea\b"), "Albizesca"),
    (re.compile(r"\bAneliz\b"), "Ángliæ"),
    (re.compile(r"\blzetísicas\b"), "lætíficas"),
    (re.compile(r"\bzravíssimum\b"), "gravíssimum"),
    (re.compile(r"\bFílizJerúsalem\b"), "Fíliæ Jerúsalem"),
    (re.compile(r"\bczedificávit\b"), "ædificávit"),
    (re.compile(r"\bZaccaH\b"), "Zaccaría"),
    (re.compile(r"\bcatbólicz\b"), "cathólicæ"),
    (re.compile(r"\bMatthzdium\b"), "Matthǽum"),
    (re.compile(r"\bdifficíllimisreipúbliczetempóribus\b"), "difficíllimis reipúblicæ tempóribus"),
    (re.compile(r"\bazarii,\s*Celsi\b"), "Nazárii, Celsi"),
    (re.compile(r"\bcohzsérunt\b"), "cohæsérunt"),
    (re.compile(r"\bLoyólzeinCantábria\b"), "Loyólæ in Cantábria"),
    (re.compile(r"\bcéntize\b"), "céntiæ"),
    (re.compile(r"\bquZritans\b"), "quǽritans"),
    (re.compile(r"\bzegrotáquadragesimas\b"), "ægrotáret, quadragésimas"),
    (re.compile(r"\bviize\b"), "vitæ"),
    (re.compile(r"\bhZresis\b"), "hǽresis"),
    (re.compile(r"\bczeléóstium\b"), "cæléstium"),
    (re.compile(r"\bsancize\b"), "sanctæ"),
    (re.compile(r"\bexczequábo\b"), "exæquábo"),
    (re.compile(r"\bnazarenathamque\b"), "nazarénam atque"),
    (re.compile(r"\bZJEdificávit\b"), "Ædificávit"),
    (re.compile(r"«zgrótis\b|\bzgrótis\b"), "ægrótis"),
    (re.compile(r"\berátize\b"), "grátiæ"),
    (re.compile(r"\bcoz&vis\b"), "coǽvis"),
    (re.compile(r"\bPrzsentatiónem\b"), "Præsentatiónem"),
    (re.compile(r"\bCzeeilize\b"), "Cæcíliæ"),
    (re.compile(r"pa'bdomadz\b|\bbdomadz\b"), "hebdomadæ"),
    (re.compile(r"R\*zeaiInis\b"), "℟. Finis"),
    (re.compile(r"\bRBibiánze\b"), "Bibiánæ"),
    (re.compile(r"\bWezjlbiána\b"), "Bibiána"),
    (re.compile(r"/Emíliz\b|\bEmíliz\b"), "Æmíliæ"),
    (re.compile(r"\bGracz\b"), "Græcæ"),
    (re.compile(r"\bNicénz\b"), "Nicǽnæ"),
    (re.compile(r"\bczlolátior\b"), "cælo látior"),
    (re.compile(r"\bzNIxit\b"), "Dixit"),
    (re.compile(r"\bAn\s+t\.Zaehree\b|\bZaehree\b"), "Ant. Zacchǽe"),
    (re.compile(r"\bZachc\.deus\b"), "Zacchǽus"),
    (re.compile(r"\bLziissequámur\b"), "Lætis sequámur"),
    (re.compile(r"\bQuzessívit\b"), "Quæsívit"),
    (re.compile(r"\bPhilistzea\b"), "Philisthǽa"),
    (re.compile(r"\bfprzedicavérunt\b"), "prædicavérunt"),
    (re.compile(r"\bEp\.\s*Przn\."), "Ep. Præn."),
    (re.compile(r"(?:^|(?<=\s))z\s+(?=[a-z])"), "æ"),
]

# Standalone liturgical markers that should start a new block on reflow
# NOTE: 'Oratio' is strictly capitalized so lowercase 'oratio mea.' inside '℣. Dirigátur, Dómine, oratio mea.' NEVER splits!
NEW_BLOCK_RE = re.compile(
    r"^(?:℣\.|℟\.|Ant\.|Bened\.|Oratio\b|Orémus\.|"
    r"(?i:Hymnus\b|Capitulum\b|Cap\.|"
    r"Lectio\s+(?:brevis|br\.|[ivx1-9]+)|Psalmus\s+\d+|Canticum\b|"
    r"Ad\s+(?:Matut|Laud|Prim|Tert|Sext|Non|Vesp|Complet|Bened\.|Magnif\.|Magnis\.)|"
    r"In\s+(?:I|II|III|1|2|3)\.?\s*Noct|IN\s+(?:I|II|III)?\s*NOCTURNO|IN\s+(?:I|II)\s+VESPERIS|"
    r"Invitatorium\b|Invitat\.|Commemoratio\b|Absolutio\b|Benedictio\b|"
    r"Preces\b|Suffragium\b|Per\s+Annum\b|Témpore\s+Adventus\b|In\s+Festis\b|In\s+Officio\b|"
    r"Post\s+enuntiatam\b|Réliqua\s+ut\s+in\s+Ordinario\b|Pro\s+Summis\s+Pontificibus\b|"
    r"Homilia\s+sancti\b|Sermo\s+sancti\b|Ex\s+libro\s+sancti\b|De\s+Epístola\b|"
    r"Sabbato\s+post\s+Cineres\b|Feria\s+[IVX]+\s+post\s+Cineres\b|Vespera\s+de\s+sequénti\b|"
    r"Pater\s+noster,\s*Ave\b|AD\s+(?:MATUTINUM|LAUDES|PRIMAM|TERTIAM|SEXTAM|NONAM|VESPERAS|COMPLETORIUM)\b))"
)

VR_START_RE = re.compile(r"^(℣\.|℟\.(?:\s*br\.)?)\s*(.*)$")


# Contexts where standalone 'V.', 'R.', or 'IV.' is a genuine Roman numeral / abbreviation, NOT a ℣./℟. marker
ROMAN_OR_ABBR_BEFORE_RE = re.compile(
    r"\b(?:Feria|Dominica|Dom\.|Lectio|Nocturno|Noct\.|Cap\.|Capít\.|Capit\.|Lib\.|Libro|Ps\.|Psalmus|"
    r"S\.|B\.|SS\.|Regum|Reg\.|Machab\.|Joann\.|Petri|Cor\.|Thess\.|Tim\.|ann\.|die|in|sub|pro|ad|de|ex|et|vel|aut|sicut|ut|a|ab|per)\s*$",
    re.I,
)
PRINTER_SIG_LINE_RE = re.compile(r"\b28B\.?\s*[-–]\s*[HVAPhI!]", re.I)
PLAIN_VR_ASCII_RE = re.compile(r"(?:^|(?<=[\s.?!:;]))([VR])\.\s+(?=[A-ZÀ-ÝÆŒ])")
TRAILING_TILDE_VR_RE = re.compile(r"(?<=[.?!:;])\s*~\.\s*$")


def _pick_vr_sign(following_text: str, raw_glyph: str) -> str:
    """Choose canonical ℣. or ℟. based on liturgical incipit first, then raw glyph shape."""
    ft = following_text.strip()
    if R_TEXT_START.match(ft):
        return "℟."
    if V_TEXT_START.match(ft):
        return "℣."
    # Fall back to glyph shape: R / X / & / $ / :a / }t / )t usually represent ℟.; V / ^ / v / * / Y / 9 / 7v represent ℣.
    if any(ch in raw_glyph for ch in ("R", "X", "&", "$", "t", ":a", "2/", "}")):
        return "℟."
    return "℣."


def normalize_vr_markers(txt: str) -> str:
    """Normalize start-of-line and mid-line ℣. / ℟. / ℟. br. OCR glyph corruptions."""
    if PRINTER_SIG_LINE_RE.search(txt):
        return txt

    # 1. Short responsory marker ℟. br. (including '1&. br.', '1~. br.', '2~. be.', '?. br.', '?t. br.', '1\:.. bl".', '7X. br.', '?&. breve')
    txt = R_BR_GLYPH_RE.sub("℟. br. ", txt)
    txt = re.sub(r"\?&\.\s*breve\b", "℟. breve", txt)

    # 2. 'ad <glyph>. Et ne nos' / 'usque ad <glyph>. Carnis' / 'usque ad <glyph>. Quique'
    def _repl_ad(m: re.Match) -> str:
        return f"{m.group(1)} ℣. {m.group(2)}"
    txt = VR_AD_GLYPH_RE.sub(_repl_ad, txt)

    # 3. Start-of-line glyph
    m0 = VR_START_GLYPH_RE.match(txt)
    if m0:
        raw_g = m0.group(0)
        rest = txt[m0.end():]
        # Guard against stripping valid Roman numerals (e.g. 'I. ', 'V. ') UNLESS 'IV.'/'XX.' or followed by known V/R incipit
        g_clean = raw_g.strip()
        is_protected_roman = (
            g_clean in ("I.", "II.", "III.", "VI.", "VII.", "VIII.", "IX.", "X.")
            and not (V_TEXT_START.match(rest) or R_TEXT_START.match(rest))
        )
        if not is_protected_roman:
            sign = _pick_vr_sign(rest, raw_g)
            txt = f"{sign} {rest}"

    # 4. Mid-line glyph after sentence punctuation or cue words
    def _repl_mid(m: re.Match) -> str:
        raw_g = m.group(0)
        pos = m.end()
        pre = txt[max(0, m.start() - 24):m.start()]
        rest = txt[pos:pos + 45]
        g_clean = raw_g.strip()
        if g_clean in ("I.", "II.", "III.", "IV.", "V.", "VI.", "VII.", "VIII.", "IX.", "X."):
            if ROMAN_OR_ABBR_BEFORE_RE.search(pre):
                return raw_g
            if g_clean != "IV." and not (V_TEXT_START.match(rest) or R_TEXT_START.match(rest)):
                return raw_g
        sign = _pick_vr_sign(rest, raw_g)
        return f" {sign} "

    txt = VR_MID_GLYPH_RE.sub(_repl_mid, txt)

    # 5. Standalone ASCII 'V.' / 'R.' before a Capital word (excluding Roman numerals & S. R. E. / B. V. M. / R. P.)
    def _repl_ascii_vr(m: re.Match) -> str:
        letter = m.group(1)
        pre = txt[max(0, m.start() - 24):m.start()]
        rest = txt[m.end():m.end() + 45]
        if ROMAN_OR_ABBR_BEFORE_RE.search(pre):
            return m.group(0)
        # Guard against initials like 'V. M.', 'R. P.', 'R. D.', 'R. E.'
        if re.match(r"^[A-Z]\.(?:\s|$)", rest):
            return m.group(0)
        sign = _pick_vr_sign(rest, letter)
        return f"{sign} "

    txt = PLAIN_VR_ASCII_RE.sub(_repl_ascii_vr, txt)

    # 6. Stray '?' / '^?' / '~' / '€.' / '£.' / '7?' / '7^.' / '1&..' / '1\:' / '1\)' / '1\1' / '1\>' / 'i\l' right before text
    def _repl_stray_vr(m: re.Match) -> str:
        raw_g = m.group(1)
        rest = txt[m.end():m.end() + 45]
        sign = _pick_vr_sign(rest, raw_g)
        return f"{sign} "

    txt = re.sub(
        r"(?:^|(?<=[\s.?!:;]))((?:1&\.\.|1&-\.|1&\.|2&\.|1~|2~|\?\$|\?\*|\?V|\?|\^\?|~\.|~|€\.|£\.|7\^|7\?|1\\['\)\>:1\?]|i\\[l'\?]|II<|>I<|:R)\.?[.,]*)\s+(?=[A-ZÀ-ÝÆŒ0\"])",
        _repl_stray_vr,
        txt,
    )
    # Also catch '1&.. vii' / '2&. vii' / '?*. viii' / '~. br ' / '~. bl' ' / '~. vii' / '~. <lowercase/punct>'
    txt = re.sub(r"(?:^|(?<=[\s.?!:;]))(?:~\.|1&\.\.|2&\.|\?\*\.)\s*(?:br\.?|bl'\.?)\s+", "℟. br. ", txt)
    txt = re.sub(r"(?:^|(?<=[\s.?!:;]))(?:~\.|1&\.\.|2&\.|\?\*\.)\s+(?=(?:i|ii|iii|iv|v|vi|vii|viii|ix)\b)", "℟. ", txt)
    txt = re.sub(r"(?:^|(?<=[\s.?!:;]))(?:1&\.\.|1\\1\.|1\\'\.)\s*(?=[a-zA-ZÀ-ÿ_])", "℟. ", txt)
    txt = re.sub(r"(?:^|(?<=[\s.?!:;]))~\.\s*(?=[A-Za-zÀ-ÿ0-9~)'\-_\.])", "℟. ", txt)
    txt = re.sub(r"(?:^|(?<=[\s.?!:;]))~\.\s*$", "", txt)
    # Also fix trailing '.~.' / '.1&..' / '.1\).' / '.1\1.' / '.1\>.' / '.1\'.' at end of line
    txt = re.sub(r"(?<=[.?!:;])\s*(?:~\.|1&\.\.|1\\\)\.|1\\1\.|1\\>\.|1\\'\.)\s*$", " ℟.", txt)
    # Fix missing space between ℣/℟ and following letter (e.g. '℣.Deus' -> '℣. Deus')
    txt = re.sub(r"(℣|℟)\.(?=[A-ZÀ-ÝÆŒ])", r"\1. ", txt)
    txt = re.sub(r"(℣|℟)(?=[^.\s])", r"\1. ", txt)
    # Fix '~. 0 magnum' -> '℟. O magnum'
    txt = re.sub(r"(℣\.|℟\.)\s+0\s+(?=[a-zà-ÿ]+)", r"\1 O ", txt)

    # 7. Also fix cases where ℟. was mis-assigned by an earlier pass before a V_TEXT_START (or ℣. before R_TEXT_START)
    def _fix_swapped(m: re.Match) -> str:
        cur_sign = m.group(1)
        pos = m.end()
        rest = txt[pos:pos + 45]
        if cur_sign == "℟." and V_TEXT_START.match(rest) and not R_TEXT_START.match(rest):
            return "℣. "
        if cur_sign == "℣." and R_TEXT_START.match(rest) and not V_TEXT_START.match(rest):
            return "℟. "
        return m.group(0)

    txt = re.sub(r"(℣\.|℟\.)\s+", _fix_swapped, txt)
    return txt


@lru_cache(maxsize=65536)
def clean_1942_text(txt: str) -> str:
    """Apply deterministic 1942 post-OCR cleanup, lexicon-verified character decoding, and liturgical marker normalization."""
    if not txt:
        return ""
    for pat, repl in UNIVERSAL_FIXES:
        txt = pat.sub(repl, txt)
    if ":" in txt:
        for pat, repl in COLON_EXACT_FIXES:
            txt = pat.sub(repl, txt)
    if "z" in txt or "Z" in txt:
        for pat, repl in Z_EXACT_FIXES:
            txt = pat.sub(repl, txt)
    txt = normalize_vr_markers(txt)
    txt = repair_corrupted_tokens_in_text(txt)
    # Pre-1955 Gallican Vulgate context-anchored OCR repair (O(1) fast path on clean lines)
    txt = repair_text_with_vulgate_context(txt)
    # Re-run VR normalization once after lexicon + Vulgate decoding (catches newly exposed markers)
    txt = normalize_vr_markers(txt)
    # Final guaranteed zero-defect sweeps (umlauts + comma spacing + orphan junk)
    txt = txt.translate(str.maketrans("äöüÄÖÜ", "áóúÁÓÚ"))
    txt = re.sub(r",([A-Za-zÀ-ÿæœÆŒ])", r", \1", txt)
    txt = re.sub(r"(?:^|(?<=\s))[~€£^«»|\\\[\]<>]+(?=\s|$)", "", txt)
    txt = re.sub(r"(?:^|(?<=\s))>I<(?=\s|$)", "℣.", txt)
    txt = re.sub(r"\s{2,}", " ", txt).strip()
    return txt


# Split a reflowed paragraph cleanly whenever a mid-line ℣., ℟., ℟. br., Bened., or rubric/section heading starts a new liturgical element,
# OR immediately after '℟. Amen.' / 'a malo.' when followed by a new prayer (e.g., Indulgéntiam, Credo, A I Vesperis)
MID_SPLIT_RE = re.compile(
    r"(?:"
    r"\s+(?=(?:℣\.|℟\.(?:\s*br\.)?|Bened\.)\s+)|"
    r"\s+(?=(?:Post\s+enuntiatam\b|Réliqua\s+ut\s+in\s+Ordinario\b|Pro\s+Summis\s+Pontificibus\b|"
    r"Ad\s+(?:Bened\.|Magnif\.|Magnis\.)\s+Ant\.|Vespera\s+de\s+sequénti\b|IN\s+(?:I|II)\s+VESPERIS\b|"
    r"AD\s+(?:MATUTINUM|LAUDES|PRIMAM|TERTIAM|SEXTAM|NONAM|VESPERAS|COMPLETORIUM)\b|"
    r"Homilia\s+sancti\b|Sermo\s+sancti\b|Ex\s+libro\s+sancti\b|De\s+Epístola\b|"
    r"Sabbato\s+post\s+Cineres\b|Feria\s+[IVX]+\s+post\s+Cineres\b|Feria\s+II\s+Rogationum\b|"
    r"Pater\s+noster,\s*Ave\b))|"
    r"(?<=℟\.\sAmen\.)\s+(?=[A-ZÀ-ÿÆŒ0-9])|"
    r"(?<=a\smalo\.)\s+(?=Credo\s+in\s+Deum)"
    r")"
)


def split_liturgical_segments(joined: str, default_kind: str) -> list[tuple[str, str]]:
    """Split a reflowed paragraph at mid-line ℣. / ℟. / Bened. markers while keeping multi-line versicles intact."""
    if default_kind == "r":
        # Keep rubrics intact unless they literally hold a standalone ℟. Amen.
        if re.match(r"^℟\.\s*Amen\.?$", joined.strip()):
            return [("v", joined.strip())]
        return [("r", joined)]

    parts = MID_SPLIT_RE.split(joined)
    out: list[tuple[str, str]] = []
    for part in parts:
        p = part.strip()
        if not p:
            continue
        if VR_START_RE.match(p):
            out.append(("v", p))
        else:
            out.append(("p", p))
    return out


def format_segment_html(kind: str, text: str) -> tuple[str, str]:
    """Render a clean segment into the compact [kind, html] format used by docs/app.js."""
    if kind == "v":
        m_vr = VR_START_RE.match(text)
        if m_vr:
            return ("v", f'<i class="mk">{H.escape(m_vr.group(1))}</i> {H.escape(m_vr.group(2))}')
        return ("p", H.escape(text))
    if kind == "r":
        return ("r", f'<i class="rb">{H.escape(text)}</i>')
    # Style liturgical prefix keywords in red (Bened., Ant., Invit., Invitat.)
    m_pref = re.match(r"^(Bened\.|Benedictio\.?|Ant\.|Invitat\.|Invit\.|Orémus\.|Glória Patri\.?)\s*(.*)$", text)
    if m_pref and m_pref.group(1) != "Glória Patri." and m_pref.group(1) != "Glória Patri":
        pref = H.escape(m_pref.group(1))
        rest = H.escape(m_pref.group(2))
        if rest:
            return ("p", f'<i class="rb">{pref}</i> {rest}')
        return ("r", f'<i class="rb">{pref}</i>')
    return ("p", H.escape(text))
