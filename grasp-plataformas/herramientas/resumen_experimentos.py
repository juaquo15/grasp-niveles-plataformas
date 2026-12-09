"""Resume las corridas de herramientas/experimentos.py: tablas en texto y
figuras en LaTeX (pgfplots). No es parte de la solucion en C++. Solo usa la
biblioteca estandar de Python.

Uso (desde grasp-plataformas/):
  python3 herramientas/resumen_experimentos.py [--entrada salidas/experimentos]
Escribe en la carpeta de entrada:
  resumen.txt        tablas de e1..e4 (media +- desviacion de las semillas)
  figuras/*.tex      figuras para \\input (requieren pgfplots con la biblioteca
                     statistics: \\usepackage{pgfplots}, \\usepgfplotslibrary{statistics})
Los bigotes de los diagramas de caja son el minimo y el maximo de las semillas.
"""
import argparse
import csv
import os
import statistics as st
from collections import defaultdict

OFICIALES = [f'inst{i}' for i in range(1, 7)]
EXTRAS = ['extra1', 'extra2', 'extra3']
MAX_INST = ['inst1', 'inst2', 'extra1']


def cargar(ruta):
    filas = []
    for f in csv.DictReader(open(ruta)):
        for k in ('D', 'D_norm', 'tiempo_s'):
            f[k] = float(f[k])
        for k in ('cambios', 'variacion', 'violaciones', 'tercio1', 'tercio2', 'tercio3'):
            f[k] = int(f[k])
        f['tramo_plano'] = int(f.get('tramo_plano') or 0)
        filas.append(f)
    return filas


def sel(filas, **cond):
    return [f for f in filas if all(f[k] == v for k, v in cond.items())]


def media_sd(xs):
    return st.mean(xs), (st.stdev(xs) if len(xs) > 1 else 0.0)


def celda(xs, dec=2):
    m, s = media_sd(xs)
    return f'{m:.{dec}f}+-{s:.{dec}f}'


def amontonamiento(f):
    """Fraccion de bloques en el tercio mas lleno (0,33 = reparto parejo)."""
    t = [f['tercio1'], f['tercio2'], f['tercio3']]
    return max(t) / sum(t)


# ---------------------------------------------------------------- tablas
def tabla(filas, titulo, factor, valores, base, insts, etiqueta=lambda v: v):
    """Una linea por (instancia, valor del factor) con las metricas medias."""
    out = [titulo,
           f'{"inst":8} {factor:>6} | {"D":>11} | {"cambios":>9} | {"tramo":>9} | {"viol (media / max)":>18} | '
           f'{"%max tercio":>11} | {"t [s]":>6} | n']
    for i in insts:
        for v in valores:
            rs = sel(filas, instancia=i, **{**base, factor: v})
            if not rs:
                continue
            viol = [r['violaciones'] for r in rs]
            out.append(f'{i:8} {etiqueta(v):>6} | {celda([r["D"] for r in rs], 3):>11} | '
                       f'{celda([r["cambios"] for r in rs], 1):>9} | '
                       f'{celda([r["tramo_plano"] for r in rs], 1):>9} | '
                       f'{st.mean(viol):>11.2f} / {max(viol):>3} | '
                       f'{100 * st.mean([amontonamiento(r) for r in rs]):>10.0f}% | '
                       f'{st.mean([r["tiempo_s"] for r in rs]):>6.2f} | {len(rs)}')
        out.append('')
    return '\n'.join(out)


def tablas(filas, td):
    base = {'alfa': '0.3', 'iter': '50', 'movs': '123', 'tope': td}
    insts = OFICIALES + EXTRAS
    ts = []
    ts.append(tabla(filas, 'E1. Efecto de alfa (N = 50, M1+M2+M3)', 'alfa',
                    ['0', '0.1', '0.2', '0.3', '0.5', '0.7', '1'], base, insts))
    ts.append(tabla(filas, 'E2. Efecto del numero de iteraciones N (alfa = 0.3, M1+M2+M3)', 'iter',
                    ['10', '50', '100', '200'], base, insts))
    ts.append(tabla(filas, 'E3. Aporte de cada movimiento (alfa = 0.3, N = 50; 0 = sin busqueda '
                    'local, 1 = M1, 12 = M1+M2, 123 = M1+M2+M3)', 'movs',
                    ['0', '1', '12', '123'], base, insts))
    mins = [i for i in insts if sel(filas, instancia=i)[0]['objetivo'] == 'min']
    ts.append(tabla(filas, 'E4. Tope de D en las instancias min (1000 = sin tope)', 'tope',
                    ['3.5', '4.5', '5.0', '5.5', '1000'], {**base, 'tope': None}, mins))
    maxs = [i for i in insts if sel(filas, instancia=i)[0]['objetivo'] == 'max']
    if sel(filas, tope='max0.5'):
        ts.append(tabla(filas, 'E5. Tope de D en las instancias max (max0 = sin tope; tramo = mayor '
                        'tramo plano en bloques)', 'tope', ['max0', 'max0.25', 'max0.5', 'max1.0'],
                        {**base, 'tope': None}, maxs))
    return '\n'.join(ts)


# ---------------------------------------------------------------- figuras
PIE = '\\end{axis}\n\\end{tikzpicture}\n'


def fig_cajas(filas, inst, td, ruta):
    """Diagrama de cajas segun alfa para una instancia: D en las instancias max y
    cambios de altura en las min (alli D queda en el tope y no informa)."""
    metrica, ylab = ('D', '$D$') if inst in MAX_INST else ('cambios', 'cambios de altura')
    alfas = ['0', '0.1', '0.2', '0.3', '0.5', '0.7', '1']
    out = ['\\begin{tikzpicture}', '\\begin{axis}[boxplot/draw direction=y, width=0.9\\linewidth, '
           'height=5.5cm, xlabel={$\\alpha$}, ylabel={' + ylab + '}, ymajorgrids, '
           f'xtick={{{",".join(str(k + 1) for k in range(len(alfas)))}}}, '
           f'xticklabels={{{",".join(alfas)}}}]']
    for a in alfas:
        d = sorted(r[metrica] for r in sel(filas, instancia=inst, alfa=a, iter='50', movs='123', tope=td))
        q1, med, q3 = st.quantiles(d, n=4, method='inclusive')
        out.append(f'\\addplot+[boxplot prepared={{lower whisker={d[0]:.4f}, lower quartile={q1:.4f}, '
                   f'median={med:.4f}, upper quartile={q3:.4f}, upper whisker={d[-1]:.4f}}}, '
                   'black, fill=gray!25] coordinates {};')
    open(ruta, 'w').write('\n'.join(out) + '\n' + PIE)


def fig_iteraciones(filas, td, ruta):
    """D medio (instancias max) y cambios medios (instancias min) segun N."""
    ns = ['10', '50', '100', '200']
    marcas = ['*', 'square*', 'triangle*', 'diamond*', 'o', 'x']
    out = []
    for titulo, insts, metrica, ylab in (
            ('Instancias \\emph{max}', ['inst1', 'inst2'], 'D', '$D$ medio'),
            ('Instancias \\emph{min}', ['inst3', 'inst4', 'inst5', 'inst6'], 'cambios',
             'cambios de altura (media)')):
        out.append('\\begin{tikzpicture}')
        out.append(f'\\begin{{axis}}[title={{{titulo}}}, width=0.46\\linewidth, height=5cm, '
                   f'xlabel={{iteraciones $N$}}, ylabel={{{ylab}}}, xmode=log, '
                   f'xtick={{{",".join(ns)}}}, xticklabels={{{",".join(ns)}}}, ymajorgrids, '
                   'legend style={font=\\scriptsize, at={(0.5,-0.35)}, anchor=north, legend columns=-1}]')
        for k, i in enumerate(insts):
            pts = ' '.join(f'({n},{st.mean([r[metrica] for r in sel(filas, instancia=i, alfa="0.3", iter=n, movs="123", tope=td)]):.4f})'
                           for n in ns)
            out.append(f'\\addplot+[mark={marcas[k]}] coordinates {{{pts}}};')
            out.append(f'\\addlegendentry{{{i}}}')
        out.append(PIE)
    open(ruta, 'w').write('\n'.join(out))


def fig_tope(filas, td, ruta):
    """Compromiso del tope: D medio frente a cambios de altura medios."""
    topes = ['3.5', '4.5', '5.0', '5.5', '1000']
    marcas = ['*', 'square*', 'triangle*', 'diamond*']
    out = ['\\begin{tikzpicture}',
           '\\begin{axis}[width=0.8\\linewidth, height=6cm, xlabel={$D$ medio}, '
           'ylabel={cambios de altura (media)}, ymajorgrids, xmajorgrids, '
           'legend style={font=\\scriptsize, at={(0.02,0.02)}, anchor=south west}]']
    for k, i in enumerate(['inst3', 'inst4', 'inst5', 'inst6']):
        pts = []
        for t in topes:
            rs = sel(filas, instancia=i, alfa='0.3', iter='50', movs='123', tope=t)
            pts.append(f'({st.mean([r["D"] for r in rs]):.3f},{st.mean([r["cambios"] for r in rs]):.2f})')
        out.append(f'\\addplot+[mark={marcas[k]}] coordinates {{{" ".join(pts)}}};')
        out.append(f'\\addlegendentry{{{i}}}')
    open(ruta, 'w').write('\n'.join(out) + '\n' + PIE)


def tab_movimientos(filas, td, ruta):
    """Tabla LaTeX del aporte de los movimientos (violaciones medias y D medio)."""
    insts = ['inst1', 'inst3', 'inst6', 'extra1', 'extra2', 'extra3']
    movs = [('0', 'Sin b.l.'), ('1', 'M1'), ('12', 'M1+M2'), ('123', 'M1+M2+M3')]
    out = ['\\begin{tabular}{l' + 'rr' * len(movs) + '}', '\\hline']
    out.append('Instancia & ' + ' & '.join(f'\\multicolumn{{2}}{{c}}{{{n}}}' for _, n in movs) + ' \\\\')
    out.append(' & ' + ' & '.join('$D$ & viol.' for _ in movs) + ' \\\\ \\hline')
    for i in insts:
        celdas = []
        for m, _ in movs:
            rs = sel(filas, instancia=i, alfa='0.3', iter='50', movs=m, tope=td)
            celdas += [f'{st.mean([r["D"] for r in rs]):.2f}',
                       f'{st.mean([r["violaciones"] for r in rs]):.1f}']
        out.append(f'{i} & ' + ' & '.join(celdas) + ' \\\\')
    out += ['\\hline', '\\end{tabular}']
    open(ruta, 'w').write('\n'.join(out) + '\n')


def tab_oficiales(filas, td, ruta):
    """Tabla LaTeX de las 6 oficiales con la configuracion de referencia."""
    out = ['\\begin{tabular}{lcrrrr}', '\\hline',
           'Instancia & Linealidad & $D$ & Cambios & Viol. & Tiempo [s] \\\\ \\hline']
    for i in OFICIALES:
        rs = sel(filas, instancia=i, alfa='0.3', iter='50', movs='123', tope=td)
        out.append(f'{i} & {rs[0]["objetivo"]} & {celda([r["D"] for r in rs], 3).replace("+-", " $\\pm$ ")} & '
                   f'{celda([r["cambios"] for r in rs], 1).replace("+-", " $\\pm$ ")} & '
                   f'{st.mean([r["violaciones"] for r in rs]):.0f} & '
                   f'{st.mean([r["tiempo_s"] for r in rs]):.2f} \\\\')
    out += ['\\hline', '\\end{tabular}']
    open(ruta, 'w').write('\n'.join(out) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--entrada', default='salidas/experimentos')
    a = ap.parse_args()
    filas = cargar(os.path.join(a.entrada, 'corridas.csv'))
    td = [f['tope'] for f in filas
          if f['tope'] not in ('3.5', '4.5', '5.5', '1000') and not f['tope'].startswith('max')][0]
    figs = os.path.join(a.entrada, 'figuras')
    os.makedirs(figs, exist_ok=True)

    txt = tablas(filas, td)
    open(os.path.join(a.entrada, 'resumen.txt'), 'w').write(txt + '\n')
    print(txt)
    for i in ('inst1', 'inst3', 'inst5'):
        fig_cajas(filas, i, td, os.path.join(figs, f'cajas_alfa_{i}.tex'))
    fig_iteraciones(filas, td, os.path.join(figs, 'iteraciones.tex'))
    fig_tope(filas, td, os.path.join(figs, 'tope.tex'))
    tab_movimientos(filas, td, os.path.join(figs, 'tabla_movimientos.tex'))
    tab_oficiales(filas, td, os.path.join(figs, 'tabla_oficiales.tex'))
    print('Figuras en', figs)


if __name__ == '__main__':
    main()
