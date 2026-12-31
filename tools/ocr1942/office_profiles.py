#!/usr/bin/env python3
"""
office_profiles.py — Modular Per-Hour Slot-ID Combination Engine for the 1942 Breviarium Romanum.

Defines:
  1. SPECIAL_OVERRIDE_SLOTS: First-class BRV-1942-Hxx-NNN serial slots used only in
     macroscopic liturgical overrides (Sacrum Triduum / Tenebræ, Easter Octave Hæc dies,
     Office of the Dead / All Souls).
  2. BASELINE_COMBINATIONS (BRV-1942-PRF-000): The baseline ordered sequence of slot serial IDs
     for each of the 8 Canonical Hours (regular Double feast per annum on a weekday, e.g.
     a Wednesday Double in September).
  3. 16 Modular Office Profiles (BRV-1942-PRF-000 .. BRV-1942-PRF-014, incl. PRF-010P & PRF-012E):
     Each profile declares its exact ordered slot-ID combination per Hour, its source-layer
     bindings (Ordinarium / Psalterium[P01|Weekday] / Proprium / Commune), whether it alters
     the macroscopic skeleton (`macroscopic_change`), and its automatically computed
     `delta_vs_baseline` (`added`, `omitted`, `modified`).
  4. Deterministic resolvers mapping Temporal entries, Sanctoral entries, and live ordotools
     calendar days (2025–2030) to their exact Office Profile Serial ID.
"""
from __future__ import annotations

import copy
import re

HOURS = ["Matins", "Lauds", "Prime", "Terce", "Sext", "None", "Vespers", "Compline"]

# ---------------------------------------------------------------------------
# 1. Special Liturgical Override Slots injected into hours_skeleton.json
# ---------------------------------------------------------------------------

SPECIAL_OVERRIDE_SLOTS: dict[str, list[dict]] = {
    "Matins": [
        {
            "serial_id": "BRV-1942-H01-085",
            "slot": "libera_me_defunctorum",
            "title_la": "Responsorium IX Defunctorum (Líbera me, Dómine — in Officio Defunctorum / Omnium Fidelium)",
            "title_en": "Ninth Responsory of the Dead (Libera me, Domine)",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium|Commune/Defunctorum",
            "ordotools_rule": "profile==BRV-1942-PRF-014",
            "do_section_ref": "Commune/C9:Responsory9",
        },
    ],
    "Lauds": [
        {
            "serial_id": "BRV-1942-H02-035",
            "slot": "haec_dies",
            "title_la": "Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli, Hymni et Versus in Octava Paschæ)",
            "title_en": "Easter Octave Replacement Antiphon (Haec dies)",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Pascha",
            "ordotools_rule": "profile==BRV-1942-PRF-010",
            "do_section_ref": "Tempora/Pasc0-0:Haec dies",
        },
        {
            "serial_id": "BRV-1942-H02-085",
            "slot": "triduum_finale",
            "title_la": "Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum / Tenebræ)",
            "title_en": "Triduum Tenebrae Conclusion (Christus factus est, Miserere, Respice)",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Quadragesima",
            "ordotools_rule": "profile==BRV-1942-PRF-011",
            "do_section_ref": "Tempora/Quad6-4:Triduum Finale",
        },
        {
            "serial_id": "BRV-1942-H02-095",
            "slot": "defunctorum_finale",
            "title_la": "Pater (secreto) · Psalmus 129 (De profúndis) · Oratio Fidélium · ℣. Réquiem ætérnam · ℣. Requiéscant in pace",
            "title_en": "Office of the Dead Lauds Conclusion",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Commune/Defunctorum",
            "ordotools_rule": "profile==BRV-1942-PRF-014",
            "do_section_ref": "Commune/C9:Laudes Finale",
        },
    ],
    "Prime": [
        {
            "serial_id": "BRV-1942-H03-045",
            "slot": "haec_dies",
            "title_la": "Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli et Resp. brevis in Octava Paschæ)",
            "title_en": "Easter Octave Replacement Antiphon (Haec dies)",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Pascha",
            "ordotools_rule": "profile==BRV-1942-PRF-010",
            "do_section_ref": "Tempora/Pasc0-0:Haec dies",
        },
        {
            "serial_id": "BRV-1942-H03-075",
            "slot": "triduum_finale",
            "title_la": "Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum)",
            "title_en": "Triduum Prime Conclusion",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Quadragesima",
            "ordotools_rule": "profile==BRV-1942-PRF-011",
            "do_section_ref": "Tempora/Quad6-4:Triduum Finale",
        },
    ],
    "Terce": [
        {
            "serial_id": "BRV-1942-H04-045",
            "slot": "haec_dies",
            "title_la": "Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli et Resp. brevis in Octava Paschæ)",
            "title_en": "Easter Octave Replacement Antiphon (Haec dies)",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Pascha",
            "ordotools_rule": "profile==BRV-1942-PRF-010",
            "do_section_ref": "Tempora/Pasc0-0:Haec dies",
        },
        {
            "serial_id": "BRV-1942-H04-065",
            "slot": "triduum_finale",
            "title_la": "Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum)",
            "title_en": "Triduum Terce Conclusion",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Quadragesima",
            "ordotools_rule": "profile==BRV-1942-PRF-011",
            "do_section_ref": "Tempora/Quad6-4:Triduum Finale",
        },
    ],
    "Sext": [
        {
            "serial_id": "BRV-1942-H05-045",
            "slot": "haec_dies",
            "title_la": "Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli et Resp. brevis in Octava Paschæ)",
            "title_en": "Easter Octave Replacement Antiphon (Haec dies)",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Pascha",
            "ordotools_rule": "profile==BRV-1942-PRF-010",
            "do_section_ref": "Tempora/Pasc0-0:Haec dies",
        },
        {
            "serial_id": "BRV-1942-H05-065",
            "slot": "triduum_finale",
            "title_la": "Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum)",
            "title_en": "Triduum Sext Conclusion",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Quadragesima",
            "ordotools_rule": "profile==BRV-1942-PRF-011",
            "do_section_ref": "Tempora/Quad6-4:Triduum Finale",
        },
    ],
    "None": [
        {
            "serial_id": "BRV-1942-H06-045",
            "slot": "haec_dies",
            "title_la": "Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli et Resp. brevis in Octava Paschæ)",
            "title_en": "Easter Octave Replacement Antiphon (Haec dies)",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Pascha",
            "ordotools_rule": "profile==BRV-1942-PRF-010",
            "do_section_ref": "Tempora/Pasc0-0:Haec dies",
        },
        {
            "serial_id": "BRV-1942-H06-065",
            "slot": "triduum_finale",
            "title_la": "Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum)",
            "title_en": "Triduum None Conclusion",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Quadragesima",
            "ordotools_rule": "profile==BRV-1942-PRF-011",
            "do_section_ref": "Tempora/Quad6-4:Triduum Finale",
        },
    ],
    "Vespers": [
        {
            "serial_id": "BRV-1942-H07-035",
            "slot": "haec_dies",
            "title_la": "Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli, Hymni et Versus in Octava Paschæ)",
            "title_en": "Easter Octave Replacement Antiphon (Haec dies)",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Pascha",
            "ordotools_rule": "profile==BRV-1942-PRF-010",
            "do_section_ref": "Tempora/Pasc0-0:Haec dies",
        },
        {
            "serial_id": "BRV-1942-H07-085",
            "slot": "triduum_finale",
            "title_la": "Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum)",
            "title_en": "Triduum Vespers Conclusion",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Quadragesima",
            "ordotools_rule": "profile==BRV-1942-PRF-011",
            "do_section_ref": "Tempora/Quad6-4:Triduum Finale",
        },
        {
            "serial_id": "BRV-1942-H07-095",
            "slot": "defunctorum_finale",
            "title_la": "Pater (secreto) · Psalmus 145 (Lauda ánima mea) · Oratio Fidélium · ℣. Réquiem ætérnam · ℣. Requiéscant in pace",
            "title_en": "Office of the Dead Vespers Conclusion",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Commune/Defunctorum",
            "ordotools_rule": "profile==BRV-1942-PRF-014",
            "do_section_ref": "Commune/C9:Vespera Finale",
        },
    ],
    "Compline": [
        {
            "serial_id": "BRV-1942-H08-075",
            "slot": "haec_dies",
            "title_la": "Antiphona: Hæc dies, quam fecit Dóminus (loco Hymni, Capituli et Resp. brevis in Octava Paschæ)",
            "title_en": "Easter Octave Compline Replacement Antiphon (Haec dies)",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Pascha",
            "ordotools_rule": "profile==BRV-1942-PRF-010",
            "do_section_ref": "Tempora/Pasc0-0:Haec dies",
        },
        {
            "serial_id": "BRV-1942-H08-105",
            "slot": "triduum_finale",
            "title_la": "Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum)",
            "title_en": "Triduum Compline Conclusion",
            "mutability": "override_only",
            "fixed": True,
            "source_layer": "Proprium/Quadragesima",
            "ordotools_rule": "profile==BRV-1942-PRF-011",
            "do_section_ref": "Tempora/Quad6-4:Triduum Finale",
        },
    ],
}


# ---------------------------------------------------------------------------
# 2. Baseline Slot-ID Combinations per Hour (BRV-1942-PRF-000)
#    Reference benchmark: Regular Double Feast per annum on a weekday
#    (e.g., a Double feast on a Wednesday in September — Scheme B)
# ---------------------------------------------------------------------------

BASELINE_HOURS: dict[str, dict] = {
    "Matins": {
        "slots": [
            "BRV-1942-H01-010", "BRV-1942-H01-020", "BRV-1942-H01-030",
            "BRV-1942-H01-040", "BRV-1942-H01-050",
            "BRV-1942-H01-060", "BRV-1942-H01-070", "BRV-1942-H01-080",
            "BRV-1942-H01-090",
        ],
        "psalter_mode": "commune_or_proper_9ps",
        "nocturns": 3,
        "lessons": 9,
        "modifiers": {"acclamation": "Alleluia", "gloria_patri": True, "te_deum": True},
    },
    "Lauds": {
        "slots": [
            "BRV-1942-H02-010", "BRV-1942-H02-020", "BRV-1942-H02-030",
            "BRV-1942-H02-040", "BRV-1942-H02-050", "BRV-1942-H02-060",
            "BRV-1942-H02-080", "BRV-1942-H02-090", "BRV-1942-H02-100",
        ],
        "psalter_mode": "weekday_lauds_1",
        "modifiers": {"lauds_schema": "Lauds I", "preces": None, "suffrage": False},
    },
    "Prime": {
        "slots": [
            "BRV-1942-H03-010", "BRV-1942-H03-020",
            "BRV-1942-H03-030.01", "BRV-1942-H03-030.02",
            "BRV-1942-H03-040", "BRV-1942-H03-050", "BRV-1942-H03-070",
            "BRV-1942-H03-080.01", "BRV-1942-H03-080.02", "BRV-1942-H03-080.03", "BRV-1942-H03-080.04",
        ],
        "psalter_mode": "weekday",
        "modifiers": {"capitulum": "Regi saeculorum", "athanasian": False, "preces": None, "lectio_brevis": "de_tempore"},
    },
    "Terce": {
        "slots": [
            "BRV-1942-H04-010", "BRV-1942-H04-020", "BRV-1942-H04-030",
            "BRV-1942-H04-040", "BRV-1942-H04-050", "BRV-1942-H04-070", "BRV-1942-H04-080",
        ],
        "psalter_mode": "weekday",
        "modifiers": {"hymn": "Nunc Sancte", "preces": None},
    },
    "Sext": {
        "slots": [
            "BRV-1942-H05-010", "BRV-1942-H05-020", "BRV-1942-H05-030",
            "BRV-1942-H05-040", "BRV-1942-H05-050", "BRV-1942-H05-070", "BRV-1942-H05-080",
        ],
        "psalter_mode": "weekday",
        "modifiers": {"preces": None},
    },
    "None": {
        "slots": [
            "BRV-1942-H06-010", "BRV-1942-H06-020", "BRV-1942-H06-030",
            "BRV-1942-H06-040", "BRV-1942-H06-050", "BRV-1942-H06-070", "BRV-1942-H06-080",
        ],
        "psalter_mode": "weekday",
        "modifiers": {"preces": None},
    },
    "Vespers": {
        "slots": [
            "BRV-1942-H07-010", "BRV-1942-H07-020", "BRV-1942-H07-030",
            "BRV-1942-H07-040", "BRV-1942-H07-050", "BRV-1942-H07-060",
            "BRV-1942-H07-080", "BRV-1942-H07-090", "BRV-1942-H07-100",
        ],
        "psalter_mode": "weekday",
        "modifiers": {"preces": None, "suffrage": False},
    },
    "Compline": {
        "slots": [
            "BRV-1942-H08-010", "BRV-1942-H08-020", "BRV-1942-H08-030",
            "BRV-1942-H08-040", "BRV-1942-H08-050", "BRV-1942-H08-060",
            "BRV-1942-H08-070", "BRV-1942-H08-080", "BRV-1942-H08-090",
            "BRV-1942-H08-100", "BRV-1942-H08-110", "BRV-1942-H08-120",
        ],
        "psalter_mode": "compline_B_weekday",
        "modifiers": {"preces": None, "marian_antiphon": "seasonal"},
    },
}


def _derive(overrides: dict[str, dict]) -> dict[str, dict]:
    """Clone BASELINE_HOURS and apply targeted per-Hour overrides (slots, psalter_mode, modifiers)."""
    out = copy.deepcopy(BASELINE_HOURS)
    for h, patch in overrides.items():
        if "slots" in patch:
            out[h]["slots"] = list(patch["slots"])
        if "psalter_mode" in patch:
            out[h]["psalter_mode"] = patch["psalter_mode"]
        if "nocturns" in patch:
            out[h]["nocturns"] = patch["nocturns"]
        if "lessons" in patch:
            out[h]["lessons"] = patch["lessons"]
        if "modifiers" in patch:
            out[h]["modifiers"].update(patch["modifiers"])
    return out


def compute_delta(hours_map: dict[str, dict]) -> dict[str, dict]:
    """Compute exact diff of each Hour's slot sequence & modifiers against BASELINE_HOURS (PRF-000)."""
    deltas = {}
    for h in HOURS:
        base_s = BASELINE_HOURS[h]["slots"]
        cur_s = hours_map[h]["slots"]
        omitted = [x for x in base_s if x not in cur_s]
        added = [x for x in cur_s if x not in base_s]
        mod_changes = {}
        for k, v in hours_map[h]["modifiers"].items():
            if BASELINE_HOURS[h]["modifiers"].get(k) != v:
                mod_changes[k] = {"baseline": BASELINE_HOURS[h]["modifiers"].get(k), "profile": v}
        ps_changed = hours_map[h]["psalter_mode"] != BASELINE_HOURS[h]["psalter_mode"]
        if omitted or added or mod_changes or ps_changed:
            deltas[h] = {
                "omitted_slots": omitted,
                "added_slots": added,
                "psalter_mode": hours_map[h]["psalter_mode"] if ps_changed else None,
                "modifier_changes": mod_changes,
            }
    return deltas


# ---------------------------------------------------------------------------
# 3. Complete Library of 17 Modular Office Profiles (PRF-000 .. PRF-014)
# ---------------------------------------------------------------------------

def build_office_profiles() -> dict:
    raw_profiles = [
        {
            "serial_id": "BRV-1942-PRF-000",
            "profile_code": "PRF-000",
            "name_la": "Officium Festivum Ordinarium (Duplex per Annum, Schema B)",
            "name_en": "Baseline — Regular Double Feast per Annum (Weekday Scheme B)",
            "macroscopic_change": False,
            "example_day": "Double feast on a Wednesday in September (e.g. S. Matthæi / S. Januarii)",
            "ordotools_trigger": "scheme=='B' and rank in ('d','dm') and not penitential and not paschaltide",
            "hours": copy.deepcopy(BASELINE_HOURS),
        },
        {
            "serial_id": "BRV-1942-PRF-001",
            "profile_code": "PRF-001",
            "name_la": "Officium Festivum Solemne (Duplex I/II classis, Schema A)",
            "name_en": "Solemn Feast — Double of I/II Class (Festive Scheme A Psalter)",
            "macroscopic_change": False,
            "example_day": "S. Andreæ Apostoli (30 Nov), Conceptio Immaculata (8 Dec), SS. Petri et Pauli (29 Jun)",
            "ordotools_trigger": "scheme=='A' and rank in ('d I cl','d II cl','dm') and not triduum/octava_paschae",
            "hours": _derive({
                "Lauds": {"psalter_mode": "dominica_lauds_1"},
                "Prime": {"psalter_mode": "dominica", "modifiers": {"lectio_brevis": "de_festo"}},
                "Terce": {"psalter_mode": "dominica"},
                "Sext": {"psalter_mode": "dominica"},
                "None": {"psalter_mode": "dominica"},
                "Vespers": {"psalter_mode": "festum_proper_psalms"},
                "Compline": {"psalter_mode": "compline_A_dominica"},
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-002",
            "profile_code": "PRF-002",
            "name_la": "Officium Semiduplex per Annum (Schema B cum Precibus & Suffragio)",
            "name_en": "Semidouble Feast per Annum (adds Dominical Preces & Suffrage)",
            "macroscopic_change": False,
            "example_day": "S. Damasi I Papæ (11 Dec), S. Marcelli PM (16 Jan)",
            "ordotools_trigger": "scheme=='B' and rank=='sd' and not infra_octavam",
            "hours": _derive({
                "Lauds": {"modifiers": {"suffrage": "omnes"}},
                "Prime": {
                    "slots": [
                        "BRV-1942-H03-010", "BRV-1942-H03-020",
                        "BRV-1942-H03-030.01", "BRV-1942-H03-030.02",
                        "BRV-1942-H03-040", "BRV-1942-H03-050", "BRV-1942-H03-060", "BRV-1942-H03-070",
                        "BRV-1942-H03-080.01", "BRV-1942-H03-080.02", "BRV-1942-H03-080.03", "BRV-1942-H03-080.04",
                    ],
                    "modifiers": {"preces": "dominicales"},
                },
                "Vespers": {"modifiers": {"suffrage": "omnes"}},
                "Compline": {"modifiers": {"preces": "dominicales"}},
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-003",
            "profile_code": "PRF-003",
            "name_la": "Officium Simplex & Sanctæ Mariæ in Sabbato (1 Nocturnus, 3 Lectiones)",
            "name_en": "Simple Feast & Saturday of B.M.V. (1 Nocturn, 3 Lessons, I Vespers only)",
            "macroscopic_change": False,
            "example_day": "S. Mariæ in Sabbato, Octava S. Joannis (3 Jan), S. Blasii (3 Feb)",
            "ordotools_trigger": "rank=='s' or id=='lady_saturday'",
            "hours": _derive({
                "Matins": {
                    "slots": [
                        "BRV-1942-H01-010", "BRV-1942-H01-020", "BRV-1942-H01-030",
                        "BRV-1942-H01-040", "BRV-1942-H01-050",
                        "BRV-1942-H01-060", "BRV-1942-H01-090",
                    ],
                    "psalter_mode": "weekday_9ps_1noct",
                    "nocturns": 1,
                    "lessons": 3,
                },
                "Lauds": {"modifiers": {"suffrage": "omnes"}},
                "Prime": {
                    "slots": [
                        "BRV-1942-H03-010", "BRV-1942-H03-020",
                        "BRV-1942-H03-030.01", "BRV-1942-H03-030.02",
                        "BRV-1942-H03-040", "BRV-1942-H03-050", "BRV-1942-H03-060", "BRV-1942-H03-070",
                        "BRV-1942-H03-080.01", "BRV-1942-H03-080.02", "BRV-1942-H03-080.03", "BRV-1942-H03-080.04",
                    ],
                    "modifiers": {"preces": "dominicales"},
                },
                "Vespers": {"modifiers": {"suffrage": "omnes", "vespers_kind": "I_Vespers_only"}},
                "Compline": {"modifiers": {"preces": "dominicales"}},
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-004",
            "profile_code": "PRF-004",
            "name_la": "Officium Dominicale per Annum (post Epiphaniam / post Pentecosten)",
            "name_en": "Ordinary Sunday per Annum (Scheme A, Quicumque at Prime, Preces & Suffrage)",
            "macroscopic_change": False,
            "example_day": "Dominica IV post Epiphaniam, Dominica X post Pentecosten",
            "ordotools_trigger": "sunday and season in ('Epiphania','Pentecoste_Post_Pentecosten')",
            "hours": _derive({
                "Matins": {"psalter_mode": "dominica_3noct_9ps"},
                "Lauds": {"psalter_mode": "dominica_lauds_1", "modifiers": {"suffrage": "omnes"}},
                "Prime": {
                    "slots": [
                        "BRV-1942-H03-010", "BRV-1942-H03-020",
                        "BRV-1942-H03-030.01", "BRV-1942-H03-030.02", "BRV-1942-H03-030.03",
                        "BRV-1942-H03-040", "BRV-1942-H03-050", "BRV-1942-H03-060", "BRV-1942-H03-070",
                        "BRV-1942-H03-080.01", "BRV-1942-H03-080.02", "BRV-1942-H03-080.03", "BRV-1942-H03-080.04",
                    ],
                    "psalter_mode": "dominica",
                    "modifiers": {"athanasian": True, "preces": "dominicales"},
                },
                "Terce": {"psalter_mode": "dominica"},
                "Sext": {"psalter_mode": "dominica"},
                "None": {"psalter_mode": "dominica"},
                "Vespers": {"psalter_mode": "dominica", "modifiers": {"suffrage": "omnes"}},
                "Compline": {"psalter_mode": "compline_A_dominica", "modifiers": {"preces": "dominicales"}},
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-005",
            "profile_code": "PRF-005",
            "name_la": "Officium Feriale per Annum (1 Nocturnus, sine Te Deum, Pacem et veritátem)",
            "name_en": "Ordinary Feria per Annum (1 Nocturn, no Te Deum, Ferial Chapter at Prime)",
            "macroscopic_change": False,
            "example_day": "Feria IV post Dominicam XII post Pentecosten",
            "ordotools_trigger": "feria and season in ('Epiphania','Pentecoste_Post_Pentecosten') and not ember",
            "hours": _derive({
                "Matins": {
                    "slots": [
                        "BRV-1942-H01-010", "BRV-1942-H01-020", "BRV-1942-H01-030",
                        "BRV-1942-H01-040", "BRV-1942-H01-050",
                        "BRV-1942-H01-060",
                    ],
                    "psalter_mode": "weekday_9ps_1noct",
                    "nocturns": 1,
                    "lessons": 3,
                    "modifiers": {"te_deum": False},
                },
                "Lauds": {"modifiers": {"suffrage": "omnes"}},
                "Prime": {
                    "slots": [
                        "BRV-1942-H03-010", "BRV-1942-H03-020",
                        "BRV-1942-H03-030.01", "BRV-1942-H03-030.02",
                        "BRV-1942-H03-040", "BRV-1942-H03-050", "BRV-1942-H03-060", "BRV-1942-H03-070",
                        "BRV-1942-H03-080.01", "BRV-1942-H03-080.02", "BRV-1942-H03-080.03", "BRV-1942-H03-080.04",
                    ],
                    "modifiers": {"capitulum": "Pacem et veritatem", "preces": "dominicales"},
                },
                "Vespers": {"modifiers": {"suffrage": "omnes"}},
                "Compline": {"modifiers": {"preces": "dominicales"}},
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-006",
            "profile_code": "PRF-006",
            "name_la": "Dominica Pœnitentialis (Adventus, Septuagesima, Quadragesima, Passionis)",
            "name_en": "Penitential Sunday (Lauds II Miserere, no Te Deum, no Quicumque, Laus tibi from Sept.)",
            "macroscopic_change": False,
            "example_day": "Dominica I Adventus, Dominica Septuagesimæ, Dominica I Quadragesimæ, Dominica in Palmis",
            "ordotools_trigger": "sunday and season in ('Adventus','Septuagesima','Quadragesima')",
            "hours": _derive({
                "Matins": {
                    "slots": [
                        "BRV-1942-H01-010", "BRV-1942-H01-020", "BRV-1942-H01-030",
                        "BRV-1942-H01-040", "BRV-1942-H01-050",
                        "BRV-1942-H01-060", "BRV-1942-H01-070", "BRV-1942-H01-080",
                    ],
                    "psalter_mode": "dominica_3noct_9ps",
                    "modifiers": {"te_deum": False, "acclamation": "Laus_tibi_from_Septuagesima"},
                },
                "Lauds": {
                    "psalter_mode": "dominica_lauds_2_miserere",
                    "modifiers": {"lauds_schema": "Lauds II (Ps. 50 Miserere)"},
                },
                "Prime": {
                    "slots": [
                        "BRV-1942-H03-010", "BRV-1942-H03-020",
                        "BRV-1942-H03-030.01", "BRV-1942-H03-030.02",
                        "BRV-1942-H03-040", "BRV-1942-H03-050", "BRV-1942-H03-060", "BRV-1942-H03-070",
                        "BRV-1942-H03-080.01", "BRV-1942-H03-080.02", "BRV-1942-H03-080.03", "BRV-1942-H03-080.04",
                    ],
                    "psalter_mode": "dominica",
                    "modifiers": {"athanasian": False, "preces": "dominicales"},
                },
                "Terce": {"psalter_mode": "dominica"},
                "Sext": {"psalter_mode": "dominica"},
                "None": {"psalter_mode": "dominica"},
                "Vespers": {"psalter_mode": "dominica"},
                "Compline": {"psalter_mode": "compline_A_dominica", "modifiers": {"preces": "dominicales"}},
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-007",
            "profile_code": "PRF-007",
            "name_la": "Feria Major & Quatuor Tempora (Laudes II, Preces Feriales ad omnes Horas)",
            "name_en": "Penitential Feria & Ember Day (1 Nocturn, no Te Deum, Lauds II, Ferial Preces at all Hours)",
            "macroscopic_change": False,
            "example_day": "Feria IV Cinerum, Feria VI in Quadragesima, Feria IV Quatuor Temporum Adventus/Septembris",
            "ordotools_trigger": "(feria and season in ('Adventus','Septuagesima','Quadragesima')) or ember_day",
            "hours": _derive({
                "Matins": {
                    "slots": [
                        "BRV-1942-H01-010", "BRV-1942-H01-020", "BRV-1942-H01-030",
                        "BRV-1942-H01-040", "BRV-1942-H01-050",
                        "BRV-1942-H01-060",
                    ],
                    "psalter_mode": "weekday_9ps_1noct",
                    "nocturns": 1,
                    "lessons": 3,
                    "modifiers": {"te_deum": False, "acclamation": "Laus_tibi_from_Septuagesima"},
                },
                "Lauds": {
                    "slots": [
                        "BRV-1942-H02-010", "BRV-1942-H02-020", "BRV-1942-H02-030",
                        "BRV-1942-H02-040", "BRV-1942-H02-050", "BRV-1942-H02-060",
                        "BRV-1942-H02-070", "BRV-1942-H02-080", "BRV-1942-H02-090", "BRV-1942-H02-100",
                    ],
                    "psalter_mode": "weekday_lauds_2_miserere",
                    "modifiers": {"lauds_schema": "Lauds II (Ps. 50 Miserere)", "preces": "feriales"},
                },
                "Prime": {
                    "slots": [
                        "BRV-1942-H03-010", "BRV-1942-H03-020",
                        "BRV-1942-H03-030.01", "BRV-1942-H03-030.02",
                        "BRV-1942-H03-040", "BRV-1942-H03-050", "BRV-1942-H03-060", "BRV-1942-H03-070",
                        "BRV-1942-H03-080.01", "BRV-1942-H03-080.02", "BRV-1942-H03-080.03", "BRV-1942-H03-080.04",
                    ],
                    "modifiers": {"capitulum": "Pacem et veritatem", "preces": "feriales"},
                },
                "Terce": {
                    "slots": [
                        "BRV-1942-H04-010", "BRV-1942-H04-020", "BRV-1942-H04-030",
                        "BRV-1942-H04-040", "BRV-1942-H04-050", "BRV-1942-H04-060", "BRV-1942-H04-070", "BRV-1942-H04-080",
                    ],
                    "modifiers": {"preces": "feriales"},
                },
                "Sext": {
                    "slots": [
                        "BRV-1942-H05-010", "BRV-1942-H05-020", "BRV-1942-H05-030",
                        "BRV-1942-H05-040", "BRV-1942-H05-050", "BRV-1942-H05-060", "BRV-1942-H05-070", "BRV-1942-H05-080",
                    ],
                    "modifiers": {"preces": "feriales"},
                },
                "None": {
                    "slots": [
                        "BRV-1942-H06-010", "BRV-1942-H06-020", "BRV-1942-H06-030",
                        "BRV-1942-H06-040", "BRV-1942-H06-050", "BRV-1942-H06-060", "BRV-1942-H06-070", "BRV-1942-H06-080",
                    ],
                    "modifiers": {"preces": "feriales"},
                },
                "Vespers": {
                    "slots": [
                        "BRV-1942-H07-010", "BRV-1942-H07-020", "BRV-1942-H07-030",
                        "BRV-1942-H07-040", "BRV-1942-H07-050", "BRV-1942-H07-060",
                        "BRV-1942-H07-070", "BRV-1942-H07-080", "BRV-1942-H07-090", "BRV-1942-H07-100",
                    ],
                    "modifiers": {"preces": "feriales"},
                },
                "Compline": {"modifiers": {"preces": "dominicales"}},
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-008",
            "profile_code": "PRF-008",
            "name_la": "Vigilia Communis vel Privilegiata (Nativitatis, Epiphaniæ, Ascensionis, Pentecostes)",
            "name_en": "Vigil Office (1 Nocturn Gospel Homily, no Te Deum, I Vespers of following Feast)",
            "macroscopic_change": False,
            "example_day": "Vigilia Nativitatis (24 Dec), Vigilia Epiphaniæ (5 Jan), Vigilia Pentecostes",
            "ordotools_trigger": "day_kind=='vigil'",
            "hours": _derive({
                "Matins": {
                    "slots": [
                        "BRV-1942-H01-010", "BRV-1942-H01-020", "BRV-1942-H01-030",
                        "BRV-1942-H01-040", "BRV-1942-H01-050",
                        "BRV-1942-H01-060",
                    ],
                    "psalter_mode": "weekday_or_proper",
                    "nocturns": 1,
                    "lessons": 3,
                    "modifiers": {"te_deum": False},
                },
                "Lauds": {"psalter_mode": "weekday_lauds_2_or_proper"},
                "Prime": {
                    "slots": [
                        "BRV-1942-H03-010", "BRV-1942-H03-020",
                        "BRV-1942-H03-030.01", "BRV-1942-H03-030.02",
                        "BRV-1942-H03-040", "BRV-1942-H03-050", "BRV-1942-H03-060", "BRV-1942-H03-070",
                        "BRV-1942-H03-080.01", "BRV-1942-H03-080.02", "BRV-1942-H03-080.03", "BRV-1942-H03-080.04",
                    ],
                    "modifiers": {"preces": "dominicales_or_feriales"},
                },
                "Vespers": {"psalter_mode": "festum_I_vespers_sequenti"},
                "Compline": {"psalter_mode": "compline_A_dominica"},
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-009",
            "profile_code": "PRF-009",
            "name_la": "Officium Temporis Paschalis (Dominica in Albis usque ad Octavam Ascensionis)",
            "name_en": "Paschaltide Sunday / Feria / Feast (Paschal Doxology, Comm. de Cruce, Regina Caeli)",
            "macroscopic_change": False,
            "example_day": "Dominica II post Pascha, Feria IV post Dominicam III post Pascha",
            "ordotools_trigger": "season=='Pascha' and not octava_paschae and not ascension_vigil",
            "hours": _derive({
                "Matins": {
                    "slots": [
                        "BRV-1942-H01-010", "BRV-1942-H01-020", "BRV-1942-H01-030",
                        "BRV-1942-H01-040", "BRV-1942-H01-050",
                        "BRV-1942-H01-060", "BRV-1942-H01-090",
                    ],
                    "psalter_mode": "paschal_1noct_or_3noct_on_doubles",
                    "nocturns": 1,
                    "lessons": 3,
                    "modifiers": {"te_deum": True, "doxology": "pasch_or_asc"},
                },
                "Lauds": {"modifiers": {"suffrage": "cruce", "doxology": "pasch_or_asc"}},
                "Prime": {"modifiers": {"mtv": "Pasch_or_Asc", "double_alleluia": True}},
                "Vespers": {"modifiers": {"suffrage": "cruce", "doxology": "pasch_or_asc"}},
                "Compline": {"modifiers": {"antiphon": "Alleluia_ter", "marian_antiphon": "Regina_caeli"}},
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-010",
            "profile_code": "PRF-010",
            "name_la": "Octava Privilegiata Paschæ (Dominica Resurrectionis – Sabbatum in Albis)",
            "name_en": "MACROSCOPIC OVERRIDE — Easter Sunday & Easter Octave (1 Nocturn, Haec dies replaces Chapters/Hymns)",
            "macroscopic_change": True,
            "example_day": "Dominica Resurrectionis, Feria II–Sabbatum in Albis",
            "ordotools_trigger": "id in ('Easter','8Easter_f2..f6','EasterMonday..EasterSaturday')",
            "hours": _derive({
                "Matins": {
                    "slots": [
                        "BRV-1942-H01-010", "BRV-1942-H01-020", "BRV-1942-H01-030",
                        "BRV-1942-H01-040", "BRV-1942-H01-060", "BRV-1942-H01-090",
                    ],
                    "psalter_mode": "proper_easter_3ps",
                    "nocturns": 1,
                    "lessons": 3,
                    "modifiers": {"hymn_omitted": True, "te_deum": True},
                },
                "Lauds": {
                    "slots": [
                        "BRV-1942-H02-010", "BRV-1942-H02-020", "BRV-1942-H02-035",
                        "BRV-1942-H02-060", "BRV-1942-H02-080", "BRV-1942-H02-100",
                    ],
                    "psalter_mode": "dominica_lauds_1",
                    "modifiers": {"haec_dies_replaces_cap_hymn_v": True},
                },
                "Prime": {
                    "slots": [
                        "BRV-1942-H03-010", "BRV-1942-H03-020",
                        "BRV-1942-H03-030.01", "BRV-1942-H03-030.02",
                        "BRV-1942-H03-045", "BRV-1942-H03-070",
                        "BRV-1942-H03-080.01", "BRV-1942-H03-080.02", "BRV-1942-H03-080.03", "BRV-1942-H03-080.04",
                    ],
                    "psalter_mode": "dominica",
                    "modifiers": {"haec_dies_replaces_cap_resp": True, "mtv": "Pasch"},
                },
                "Terce": {
                    "slots": [
                        "BRV-1942-H04-010", "BRV-1942-H04-020", "BRV-1942-H04-030",
                        "BRV-1942-H04-045", "BRV-1942-H04-070", "BRV-1942-H04-080",
                    ],
                    "psalter_mode": "dominica",
                    "modifiers": {"haec_dies_replaces_cap_resp": True},
                },
                "Sext": {
                    "slots": [
                        "BRV-1942-H05-010", "BRV-1942-H05-020", "BRV-1942-H05-030",
                        "BRV-1942-H05-045", "BRV-1942-H05-070", "BRV-1942-H05-080",
                    ],
                    "psalter_mode": "dominica",
                    "modifiers": {"haec_dies_replaces_cap_resp": True},
                },
                "None": {
                    "slots": [
                        "BRV-1942-H06-010", "BRV-1942-H06-020", "BRV-1942-H06-030",
                        "BRV-1942-H06-045", "BRV-1942-H06-070", "BRV-1942-H06-080",
                    ],
                    "psalter_mode": "dominica",
                    "modifiers": {"haec_dies_replaces_cap_resp": True},
                },
                "Vespers": {
                    "slots": [
                        "BRV-1942-H07-010", "BRV-1942-H07-020", "BRV-1942-H07-035",
                        "BRV-1942-H07-060", "BRV-1942-H07-080", "BRV-1942-H07-100",
                    ],
                    "psalter_mode": "dominica",
                    "modifiers": {"haec_dies_replaces_cap_hymn_v": True},
                },
                "Compline": {
                    "slots": [
                        "BRV-1942-H08-010", "BRV-1942-H08-020", "BRV-1942-H08-030",
                        "BRV-1942-H08-040", "BRV-1942-H08-050", "BRV-1942-H08-075",
                        "BRV-1942-H08-090", "BRV-1942-H08-100", "BRV-1942-H08-110", "BRV-1942-H08-120",
                    ],
                    "psalter_mode": "compline_A_dominica",
                    "modifiers": {"haec_dies_replaces_hymn_cap_resp": True, "marian_antiphon": "Regina_caeli"},
                },
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-010P",
            "profile_code": "PRF-010P",
            "name_la": "Octava Privilegiata Pentecostes (1 Nocturnus, Veni Creator ad Tertiam)",
            "name_en": "MACROSCOPIC OVERRIDE — Pentecost Sunday & Octave (1 Nocturn 3 Lessons, Veni Creator at Terce)",
            "macroscopic_change": True,
            "example_day": "Dominica Pentecostes, Feria II–Sabbatum infra Octavam Pentecostes",
            "ordotools_trigger": "id in ('Pentecost','8Pent_f2..f5','Ember_Pent_4..s')",
            "hours": _derive({
                "Matins": {
                    "slots": [
                        "BRV-1942-H01-010", "BRV-1942-H01-020", "BRV-1942-H01-030",
                        "BRV-1942-H01-040", "BRV-1942-H01-050",
                        "BRV-1942-H01-060", "BRV-1942-H01-090",
                    ],
                    "psalter_mode": "proper_pentecost_3ps",
                    "nocturns": 1,
                    "lessons": 3,
                    "modifiers": {"doxology": "pent"},
                },
                "Lauds": {"psalter_mode": "dominica_lauds_1", "modifiers": {"doxology": "pent"}},
                "Prime": {"psalter_mode": "dominica", "modifiers": {"mtv": "Pent", "lectio_brevis": "de_festo"}},
                "Terce": {"psalter_mode": "dominica", "modifiers": {"hymn": "Veni Creator Spiritus"}},
                "Sext": {"psalter_mode": "dominica"},
                "None": {"psalter_mode": "dominica"},
                "Vespers": {"psalter_mode": "dominica", "modifiers": {"doxology": "pent"}},
                "Compline": {"psalter_mode": "compline_A_dominica", "modifiers": {"marian_antiphon": "Regina_caeli"}},
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-011",
            "profile_code": "PRF-011",
            "name_la": "Sacrum Triduum (Tenebræ: Feria V in Cœna Domini, Feria VI in Parasceve, Sabbatum Sanctum)",
            "name_en": "MAJOR MACROSCOPIC OVERRIDE — Holy Week Triduum / Tenebrae (stripped openings/hymns/Gloria; Christus factus est + Miserere + Respice)",
            "macroscopic_change": True,
            "example_day": "Feria V in Cœna Domini, Feria VI in Parasceve, Sabbatum Sanctum",
            "ordotools_trigger": "day_kind=='triduum'",
            "hours": _derive({
                "Matins": {
                    "slots": [
                        "BRV-1942-H01-010",
                        "BRV-1942-H01-060", "BRV-1942-H01-070", "BRV-1942-H01-080",
                    ],
                    "psalter_mode": "proper_triduum_9ps_sine_gloria",
                    "nocturns": 3,
                    "lessons": 9,
                    "modifiers": {
                        "acclamation": None,
                        "gloria_patri": False,
                        "absolutions_blessings": False,
                        "tu_autem": False,
                        "te_deum": False,
                        "lamentations_noct1": True,
                    },
                },
                "Lauds": {
                    "slots": [
                        "BRV-1942-H02-020", "BRV-1942-H02-060", "BRV-1942-H02-085",
                    ],
                    "psalter_mode": "proper_triduum_lauds_sine_gloria",
                    "modifiers": {"gloria_patri": False, "lauds_schema": "Triduum Tenebrae", "strepitus_at_end": True},
                },
                "Prime": {
                    "slots": [
                        "BRV-1942-H03-030.02", "BRV-1942-H03-075",
                    ],
                    "psalter_mode": "dominica_sine_ant_sine_gloria",
                    "modifiers": {"gloria_patri": False, "martyrologium": False, "capitulum": None},
                },
                "Terce": {
                    "slots": ["BRV-1942-H04-030", "BRV-1942-H04-065"],
                    "psalter_mode": "dominica_sine_ant_sine_gloria",
                    "modifiers": {"gloria_patri": False, "hymn": None},
                },
                "Sext": {
                    "slots": ["BRV-1942-H05-030", "BRV-1942-H05-065"],
                    "psalter_mode": "dominica_sine_ant_sine_gloria",
                    "modifiers": {"gloria_patri": False},
                },
                "None": {
                    "slots": ["BRV-1942-H06-030", "BRV-1942-H06-065"],
                    "psalter_mode": "dominica_sine_ant_sine_gloria",
                    "modifiers": {"gloria_patri": False},
                },
                "Vespers": {
                    "slots": ["BRV-1942-H07-020", "BRV-1942-H07-060", "BRV-1942-H07-085"],
                    "psalter_mode": "proper_triduum_vespers_sine_gloria",
                    "modifiers": {"gloria_patri": False, "holy_saturday_1ps_in_mass": True},
                },
                "Compline": {
                    "slots": ["BRV-1942-H08-030", "BRV-1942-H08-050", "BRV-1942-H08-090", "BRV-1942-H08-105"],
                    "psalter_mode": "compline_A_sine_ant_sine_gloria",
                    "modifiers": {"gloria_patri": False, "marian_antiphon": None},
                },
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-012",
            "profile_code": "PRF-012",
            "name_la": "Festum Primarium Domini (Nativitas, Circumcisio, Ascensio, Corpus Christi, Cor Jesu)",
            "name_en": "Primary Feast of Our Lord (Scheme A, Proper Psalms/Antiphons, Seasonal Doxology & Prime mtv)",
            "macroscopic_change": False,
            "example_day": "Nativitas D.N.J.C. (25 Dec), In Ascensione Domini, Festum Corporis Christi",
            "ordotools_trigger": "id in ('Christmas','Circumcision','SNameJesus','HolyFamily','Ascension','Trinity','CorpusChristi','SacredHeart','ChristKing')",
            "hours": _derive({
                "Matins": {"psalter_mode": "proper_feast_of_lord_9ps", "modifiers": {"doxology": "seasonal_lord"}},
                "Lauds": {"psalter_mode": "dominica_lauds_1", "modifiers": {"doxology": "seasonal_lord"}},
                "Prime": {"psalter_mode": "dominica", "modifiers": {"mtv": "seasonal_lord", "lectio_brevis": "de_festo"}},
                "Terce": {"psalter_mode": "dominica"},
                "Sext": {"psalter_mode": "dominica"},
                "None": {"psalter_mode": "dominica"},
                "Vespers": {"psalter_mode": "festum_proper_psalms", "modifiers": {"doxology": "seasonal_lord"}},
                "Compline": {"psalter_mode": "compline_A_dominica", "modifiers": {"doxology": "seasonal_lord"}},
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-012E",
            "profile_code": "PRF-012E",
            "name_la": "In Epiphania Domini (Matutinum sine Domine labia, Invitatorio et Hymno)",
            "name_en": "MACROSCOPIC OVERRIDE — Epiphany of the Lord (Matins omits Domine labia, Deus in adj., Invitatory & Hymn)",
            "macroscopic_change": True,
            "example_day": "In Epiphania D.N.J.C. (6 Jan)",
            "ordotools_trigger": "id=='Epiphany'",
            "hours": _derive({
                "Matins": {
                    "slots": [
                        "BRV-1942-H01-010",
                        "BRV-1942-H01-060", "BRV-1942-H01-070", "BRV-1942-H01-080",
                        "BRV-1942-H01-090",
                    ],
                    "psalter_mode": "proper_epiphany_9ps",
                    "modifiers": {"doxology": "epi", "starts_directly_at_ant1_afferte": True},
                },
                "Lauds": {"psalter_mode": "dominica_lauds_1", "modifiers": {"doxology": "epi"}},
                "Prime": {"psalter_mode": "dominica", "modifiers": {"mtv": "Epi", "lectio_brevis": "de_festo"}},
                "Terce": {"psalter_mode": "dominica"},
                "Sext": {"psalter_mode": "dominica"},
                "None": {"psalter_mode": "dominica"},
                "Vespers": {"psalter_mode": "festum_proper_psalms", "modifiers": {"doxology": "epi"}},
                "Compline": {"psalter_mode": "compline_A_dominica", "modifiers": {"doxology": "epi"}},
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-013",
            "profile_code": "PRF-013",
            "name_la": "Dies infra Octavam & Dies Octava (sine Precibus & sine Suffragio, DA.8.3)",
            "name_en": "Day Within / Octave Day (suppresses Preces & Suffragium even on Semidouble rank)",
            "macroscopic_change": False,
            "example_day": "De II–VII die infra Octavam Conceptionis Immaculatæ / Assumptionis / Epiphaniæ",
            "ordotools_trigger": "day_kind in ('infra_octavam','octave_day') and not pasch_pent_octave",
            "hours": _derive({
                "Lauds": {"modifiers": {"suffrage": False}},
                "Prime": {"modifiers": {"preces": None}},
                "Vespers": {"modifiers": {"suffrage": False}},
                "Compline": {"modifiers": {"preces": None}},
            }),
        },
        {
            "serial_id": "BRV-1942-PRF-014",
            "profile_code": "PRF-014",
            "name_la": "Commemoratio Omnium Fidelium Defunctorum (Officium Defunctorum, 2 Nov.)",
            "name_en": "MAJOR MACROSCOPIC OVERRIDE — All Souls' Day / Office of the Dead (Requiem aeternam replaces Gloria; no Hymns/Chapters/Te Deum)",
            "macroscopic_change": True,
            "example_day": "In Commemoratione Omnium Fidelium Defunctorum (2 Nov)",
            "ordotools_trigger": "mm_dd=='11-02' or 'defunctorum' in id",
            "hours": _derive({
                "Matins": {
                    "slots": [
                        "BRV-1942-H01-040",
                        "BRV-1942-H01-060", "BRV-1942-H01-070", "BRV-1942-H01-080",
                        "BRV-1942-H01-085",
                    ],
                    "psalter_mode": "proper_defunctorum_9ps_requiem",
                    "nocturns": 3,
                    "lessons": 9,
                    "modifiers": {
                        "gloria_patri": "Requiem_aeternam",
                        "absolutions_blessings": False,
                        "te_deum": False,
                        "lessons_book_of_job": True,
                    },
                },
                "Lauds": {
                    "slots": ["BRV-1942-H02-020", "BRV-1942-H02-060", "BRV-1942-H02-095"],
                    "psalter_mode": "proper_defunctorum_lauds",
                    "modifiers": {"gloria_patri": "Requiem_aeternam", "lauds_schema": "Officium Defunctorum"},
                },
                "Prime": {
                    "slots": ["BRV-1942-H03-030.02", "BRV-1942-H03-070"],
                    "psalter_mode": "defunctorum_simplified",
                    "modifiers": {"gloria_patri": "Requiem_aeternam", "martyrologium": False, "capitulum": None},
                },
                "Terce": {
                    "slots": ["BRV-1942-H04-030", "BRV-1942-H04-070"],
                    "psalter_mode": "defunctorum_simplified",
                    "modifiers": {"gloria_patri": "Requiem_aeternam", "hymn": None},
                },
                "Sext": {
                    "slots": ["BRV-1942-H05-030", "BRV-1942-H05-070"],
                    "psalter_mode": "defunctorum_simplified",
                    "modifiers": {"gloria_patri": "Requiem_aeternam"},
                },
                "None": {
                    "slots": ["BRV-1942-H06-030", "BRV-1942-H06-070"],
                    "psalter_mode": "defunctorum_simplified",
                    "modifiers": {"gloria_patri": "Requiem_aeternam"},
                },
                "Vespers": {
                    "slots": ["BRV-1942-H07-020", "BRV-1942-H07-060", "BRV-1942-H07-095"],
                    "psalter_mode": "proper_defunctorum_vespers",
                    "modifiers": {"gloria_patri": "Requiem_aeternam"},
                },
                "Compline": {
                    "slots": ["BRV-1942-H08-050", "BRV-1942-H08-090", "BRV-1942-H08-100"],
                    "psalter_mode": "defunctorum_compline",
                    "modifiers": {"gloria_patri": "Requiem_aeternam", "marian_antiphon": None},
                },
            }),
        },
    ]

    profiles = []
    for p in raw_profiles:
        p["delta_vs_baseline"] = {} if p["serial_id"] == "BRV-1942-PRF-000" else compute_delta(p["hours"])
        profiles.append(p)

    # Also build an Hour-centric index: for each of the 8 Hours, show its Baseline ID combination
    # and the distinct modular slot-ID combinations across profiles!
    by_hour = {}
    for h in HOURS:
        distinct_combos = {}
        for p in profiles:
            sig = tuple(p["hours"][h]["slots"])
            if sig not in distinct_combos:
                distinct_combos[sig] = {
                    "slot_sequence": list(sig),
                    "slot_count": len(sig),
                    "is_baseline": sig == tuple(BASELINE_HOURS[h]["slots"]),
                    "macroscopic_override": any(
                        pr["macroscopic_change"] for pr in profiles if tuple(pr["hours"][h]["slots"]) == sig
                    ),
                    "used_by_profiles": [],
                }
            distinct_combos[sig]["used_by_profiles"].append(p["serial_id"])
        by_hour[h] = {
            "baseline_profile": "BRV-1942-PRF-000",
            "baseline_slot_sequence": BASELINE_HOURS[h]["slots"],
            "distinct_slot_combinations_count": len(distinct_combos),
            "combinations": list(distinct_combos.values()),
        }

    return {
        "schema_version": "1.0.0",
        "edition": "Breviarium Romanum (1942, Divino Afflatu)",
        "id_grammar": "BRV-1942-PRF-<000..014>[E|P]",
        "baseline_profile_id": "BRV-1942-PRF-000",
        "counts": {
            "total_profiles": len(profiles),
            "standard_modular_profiles": sum(1 for p in profiles if not p["macroscopic_change"]),
            "macroscopic_override_profiles": sum(1 for p in profiles if p["macroscopic_change"]),
        },
        "by_hour_combinations": by_hour,
        "profiles": profiles,
    }


# ---------------------------------------------------------------------------
# 4. Deterministic Profile Resolvers (Temporal, Sanctoral, Live Calendar Day)
# ---------------------------------------------------------------------------

LORD_FEAST_IDS = {
    "Christmas", "Circumcision", "SNameJesus", "HolyFamily",
    "Ascension", "Trinity", "TrinitySunday", "CorpusChristi",
    "SacredHeart", "ChristKing", "ChristTheKing",
}

EASTER_OCT_IDS = {
    "Easter", "EasterSunday", "8Easter_f2", "8Easter_f3", "8Easter_f4",
    "8Easter_f5", "8Easter_f6", "8Easter_fs", "WhitSaturday", "EasterMonday", "EasterTuesday",
    "EasterWednesday", "EasterThursday", "EasterFriday", "EasterSaturday",
}

PENT_OCT_IDS = {
    "Pentecost", "8Pent_f2", "8Pent_f3", "Ember_Pent_4",
    "8Pent_f5", "Ember_Pent_6", "Ember_Pent_s",
}


def resolve_profile_for_temporal(entry: dict) -> str:
    cid = entry.get("canonical_key", "")
    oids = set(entry.get("ordotools_ids") or []) | {cid}
    scode = entry.get("season_code", "")
    dkind = entry.get("day_kind", "")
    rc = (entry.get("rank_code") or "").lower()

    if dkind == "triduum":
        return "BRV-1942-PRF-011"
    if "Epiphany" in oids:
        return "BRV-1942-PRF-012E"
    if oids & EASTER_OCT_IDS:
        return "BRV-1942-PRF-010"
    if oids & PENT_OCT_IDS:
        return "BRV-1942-PRF-010P"
    if oids & LORD_FEAST_IDS:
        return "BRV-1942-PRF-012"
    if dkind == "votiva" or "lady_saturday" in oids:
        return "BRV-1942-PRF-003"
    if dkind == "vigil":
        return "BRV-1942-PRF-008"
    if dkind == "ember_day":
        return "BRV-1942-PRF-007"
    if dkind in ("infra_octavam", "octave_day"):
        if "s" == rc.strip():
            return "BRV-1942-PRF-003"
        return "BRV-1942-PRF-013"
    if scode in ("T01", "T04", "T05"):
        if dkind == "sunday":
            return "BRV-1942-PRF-006"
        if dkind == "major_feast":
            return "BRV-1942-PRF-001"
        return "BRV-1942-PRF-007"
    if scode == "T06":
        if "d i cl" in rc or "d ii cl" in rc:
            return "BRV-1942-PRF-001"
        return "BRV-1942-PRF-009"
    if dkind in ("sunday", "resumed_sunday"):
        return "BRV-1942-PRF-004"
    if dkind == "major_feast":
        if "d i cl" in rc or "d ii cl" in rc:
            return "BRV-1942-PRF-001"
        return "BRV-1942-PRF-000"
    return "BRV-1942-PRF-005"


def resolve_profile_for_sanctoral(entry: dict) -> str:
    mmdd = entry.get("mm_dd", "")
    title = (entry.get("title_la") or "").lower()
    oids = set(entry.get("ordotools_ids") or [])
    rc = (entry.get("rank_code") or "").lower().strip()
    dkind = entry.get("day_kind", "")

    if mmdd == "11-02" or "defunct" in title or any("defunct" in o.lower() or "fidelium" in o.lower() for o in oids):
        return "BRV-1942-PRF-014"
    if dkind in ("infra_octavam", "octave_day"):
        return "BRV-1942-PRF-013"
    if "vig" in rc or "vigilia" in title:
        return "BRV-1942-PRF-008"
    if "d i cl" in rc or "d ii cl" in rc:
        return "BRV-1942-PRF-001"
    if re.search(r"\bsd\b", rc):
        return "BRV-1942-PRF-002"
    if rc == "s" or re.search(r"\bs\b", rc):
        return "BRV-1942-PRF-003"
    return "BRV-1942-PRF-000"


def resolve_profile_for_calendar_day(day: dict) -> str:
    """Resolve the exact active BRV-1942-PRF-NNN profile for a live ordotools calendar day."""
    iso = day.get("date", "")
    mmdd = iso[5:] if len(iso) >= 10 else ""
    pr = day.get("primary") or {}
    pid = pr.get("id") or ""
    title = (pr.get("title") or "").lower()
    rc = (pr.get("rank_code") or "").lower().strip()
    season = day.get("season") or ""
    office = day.get("office") or {}
    sch = office.get("scheme")

    # 1. Major Macroscopic Overrides first (order matters!)
    if pid in ("de_Palm_f5", "de_Palm_f6", "de_Palm_fs", "MaundyThursday", "HolyThursday", "GoodFriday", "HolySaturday"):
        return "BRV-1942-PRF-011"
    if mmdd == "11-02" or "omnium fidelium" in title or "defunctorum" in title:
        return "BRV-1942-PRF-014"
    if pid == "Epiphany":
        return "BRV-1942-PRF-012E"
    if pid in EASTER_OCT_IDS:
        return "BRV-1942-PRF-010"
    if pid in PENT_OCT_IDS:
        return "BRV-1942-PRF-010P"
    if pid in LORD_FEAST_IDS:
        return "BRV-1942-PRF-012"

    # 2. Vigils, Ember Days, Octaves
    if pid.startswith("V_") or "vigilia" in title or "vig" in rc:
        return "BRV-1942-PRF-008"
    if pid.startswith("Ember_") or "quatuor temporum" in title:
        return "BRV-1942-PRF-007"
    if "_oct_" in pid or "infra octavam" in title or pid.startswith("8_") or "_in_8_" in pid or pid.startswith("in_8_"):
        if rc == "s":
            return "BRV-1942-PRF-003"
        return "BRV-1942-PRF-013"

    # 3. Paschaltide (non-Octave, incl. Dominica in Albis = ordotools 'WhitSunday')
    if pid in ("WhitSunday", "LowSunday", "D_Easter_1"):
        return "BRV-1942-PRF-009"
    if season == "Pascha":
        if "d i cl" in rc or "d ii cl" in rc:
            return "BRV-1942-PRF-001"
        if "d" in rc and not pid.startswith(("D_", "de_")):
            return "BRV-1942-PRF-000" if sch == "B" else "BRV-1942-PRF-001"
        return "BRV-1942-PRF-009"

    # 4. Sundays & Ferias (Penitential vs Ordinary)
    is_penitential = season in ("Adventus", "Septuagesima_Quadragesima")
    if pid.startswith("D_") or title.startswith("dominica"):
        return "BRV-1942-PRF-006" if is_penitential else "BRV-1942-PRF-004"
    if rc == "feria" or pid.startswith(("de_", "Ash")):
        return "BRV-1942-PRF-007" if is_penitential else "BRV-1942-PRF-005"

    # 5. Sanctoral Feasts by Rank & Scheme
    if pid == "lady_saturday" or rc == "s":
        return "BRV-1942-PRF-003"
    if "d i cl" in rc or "d ii cl" in rc or sch == "A":
        return "BRV-1942-PRF-001"
    if re.search(r"\bsd\b", rc):
        return "BRV-1942-PRF-002"
    return "BRV-1942-PRF-000"
