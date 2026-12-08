# Inline subset copies of the portfolio's fonts (Instrument Serif, Poppins, Geist Mono) into each SVG,
# so GitHub renders the exact typography at minimal file size.
# Run: python build.py (needs fonttools + brotli). Reads src/*.svg, writes img/*.svg.
import base64
import glob
import io
import os
import re
from fontTools import subset
from fontTools.ttLib import TTFont

MEDIA = 'fonts'
FONTS = {
    'IS': [('InstrumentSerif-Italic.woff2', 'italic', '400')],
    'GM': [('GeistMono.woff2', 'normal', '100 900')],
    'P': [
        ('Poppins-400.woff2', 'normal', '400'),
        ('Poppins-600.woff2', 'normal', '600'),
        ('Poppins-700.woff2', 'normal', '700'),
    ],
}
os.makedirs('img', exist_ok=True)


def face(family, filename, style, weight, text):
    f = TTFont(os.path.join(MEDIA, filename))
    s = subset.Subsetter(subset.Options(flavor='woff2', layout_features=['kern']))
    s.populate(text=text)
    s.subset(f)
    b = io.BytesIO()
    f.flavor = 'woff2'
    f.save(b)
    b64 = base64.b64encode(b.getvalue()).decode()
    return (
        f"@font-face{{font-family:'{family}';font-style:{style};font-weight:{weight};"
        f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
    )


def poppins_weights_used(svg):
    weights = {'400'}
    for w in ('600', '700'):
        if f'font-weight="{w}"' in svg or f'font-weight:{w}' in svg:
            weights.add(w)
    return weights


for src in sorted(glob.glob('src/*.svg')):
    with open(src, 'r', encoding='utf-8') as fh:
        svg = fh.read()
    body = re.sub(r'<style>.*?</style>', '', svg, flags=re.S)
    text = ''.join(re.findall(r'>([^<>]+)<', body)) + ' '
    css_parts = []
    for family, variants in FONTS.items():
        if f"'{family}'" not in svg:
            continue
        allowed = poppins_weights_used(svg) if family == 'P' else None
        for filename, style, weight in variants:
            if allowed is not None and weight not in allowed:
                continue
            css_parts.append(face(family, filename, style, weight, text))
    svg = svg.replace('/*FONTS*/', ''.join(css_parts))
    out = os.path.join('img', os.path.basename(src))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(svg)
    print(f'{out} {round(len(svg) / 1024, 1)} KB')
