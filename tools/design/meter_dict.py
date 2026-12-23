import yaml, itertools, json, sys
from _paths import RULES
G = yaml.safe_load(open(RULES, encoding='utf-8'))
FEET = G['feet']

def halves(meter, final_forms):
    m = G['meters'][meter]
    out = {}
    for combo in itertools.product(*m['hashw']):
        for role_id, form in final_forms:
            for f in form['feet']:
                feet = list(combo) + [f]
                pat = ''.join(FEET[x]['pattern'] for x in feet)
                out.setdefault(pat, []).append({'feet': feet, 'final': role_id})
    return out

def dictionary(meter):
    m = G['meters'][meter]
    sadr = halves(meter, [(k, v) for k, v in m['arud'].items()])
    ajuz = halves(meter, [(k, v) for k, v in m['darb'].items()])
    sadr_tasri = halves(meter, [(k, v) for k, v in m['darb'].items()])
    pairs = {}
    for fam, fa in m['families'].items():
        for sp, segs in sadr.items():
            ss = [s for s in segs if s['final'] == fa['arud']]
            if not ss: continue
            for ap, asegs in ajuz.items():
                aa = [a for a in asegs if a['final'] == fa['darb']]
                if not aa: continue
                pairs.setdefault((sp, ap), []).append({'family': fam, 'tasri': False, 'sadr_feet': [s['feet'] for s in ss], 'ajuz_feet': [a['feet'] for a in aa]})
        # opening convention: sadr final foot follows the family's darb
        for sp, segs in sadr_tasri.items():
            ss = [s for s in segs if s['final'] == fa['darb']]
            if not ss: continue
            for ap, asegs in ajuz.items():
                aa = [a for a in asegs if a['final'] == fa['darb']]
                if not aa: continue
                pairs.setdefault((sp, ap), []).append({'family': fam, 'tasri': True, 'sadr_feet': [s['feet'] for s in ss], 'ajuz_feet': [a['feet'] for a in aa]})
    return sadr, ajuz, sadr_tasri, pairs

if __name__ == "__main__":
    summary = {}
    for meter in ('taweel', 'kamil'):
        sadr, ajuz, st, pairs = dictionary(meter)
        amb_s = {p: v for p, v in sadr.items() if len(v) > 1}
        amb_a = {p: v for p, v in ajuz.items() if len(v) > 1}
        nontasri = sum(1 for v in pairs.values() if any(not e['tasri'] for e in v))
        summary[meter] = {
            'sadr_patterns': len(sadr), 'ajuz_patterns': len(ajuz),
            'pairs_total': len(pairs), 'pairs_without_tasri': nontasri,
            'ambiguous_sadr_segmentations': len(amb_s), 'ambiguous_ajuz_segmentations': len(amb_a),
            'families_per_pair_max': max(len({e['family'] for e in v}) for v in pairs.values()),
        }
    print(json.dumps(summary, indent=1))
    # worked examples
    taw = dictionary('taweel')[3]; kam = dictionary('kamil')[3]
    ex = {
     'ahmed02_b1': ('1101110101011010110110', '1101110101011010110110', taw),
     'antara_b1': ('101011011101101110110', '101011010101101110110', kam),
     'binding_mark_bad': ('1101111101011010110110', '1101110101011010110110', taw),
    }
    for k, (s, a, d) in ex.items():
        print(k, json.dumps(d.get((s, a)), ensure_ascii=False))
    # cross-meter: is the Tawil example pattern accepted as Kamil? and vice versa
    print('taweel pair in kamil?', ('1101110101011010110110','1101110101011010110110') in kam)
    print('kamil pair in taweel?', ('101011011101101110110','101011010101101110110') in taw)
