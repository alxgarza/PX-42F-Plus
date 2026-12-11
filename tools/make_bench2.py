#!/usr/bin/env python3
"""Writes demos/BENCH2.raw: the FREE42 BENCHMARK V1.2.5 (demos/BENCH.raw) for a
middle-sized screen too, as the PX-42F's 250 x 122.

    tools/make_bench2.py

BENCH draws its pictures and table for a screen of 400 x 240 or more (the
DM42's, Plus42 on a computer); on a smaller one it draws the pictures anyway,
mostly off the screen, shows just SCORE n (p/10) at the end and leaves the
results in the matrix BRES (a row a test: iterations, ms per iteration, score =
1000 x the DM42's time / this one's, passed).

BENCH2 is BENCH (label BENCH2: both can be in memory) and a second program.
On a screen from 250 x 122 up to 400 x 240 (BTSET decides, once BENCH knows
the size) its two graphics tests run as scaled copies (BTSPI, BT3D) that fit
the screen, each picture shown a second; the table is drawn as the tests end
(BTHDR, BTROW, from BENCH's LBL 62 and 63), and after the score again whole
(BTAB). On any other screen BENCH2 does what 1.2.5 does, the same steps (a
graphics test two longer: the check for the copies). The copies do the same
work as BENCH's tests, but a number in a loop is a register (where the picture
goes): 1-2% of the test slower.

BTAB (also XEQ "BTAB" by itself, after a run) draws the table from BRES: each
test with a bar for its score on a log scale from 1 to 1M (the DM42 is 1000;
marked at 100, 10K, 1M), then SCORE, CALCULATION and GRAPHICS -- the geometric
means of all ten, the eight calculation tests and the two graphics ones, as
BENCH computes them -- and PASS. BENCH keeps no run time, so there's none.

Text is drawn as BENCH draws it: AGRAPH, ALPHA's bytes as dot columns, the
glyphs Plus42's own (bigchars in core_display.cc), 6 dots a character. Command
codes come from Plus42's command table (tools/make_graph_demo.py). BTAB's
variables are local (LSTO), gone when it ends; it draws with flags 34 and 35
clear (AGRAPH ORs) and puts them back."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_graph_demo as g  # noqa: E402

ROOT = g.ROOT
BENCH = os.path.join(ROOT, 'demos', 'BENCH.raw')
OUT = os.path.join(ROOT, 'demos', 'BENCH2.raw')


def bigchars():
    src = open(os.path.join(ROOT, 'src/core/core_display.cc'), encoding='latin-1').read()
    body = src[src.index('bigchars[138][5]'):]
    body = body[body.index('{') + 1:]
    rows = re.findall(r'\{([^{}]*)\}', body)[:138]
    return [[int(v, 16) for v in r.split(',')] for r in rows]


GLYPHS = bigchars()
CHECK = bytes([0x08, 0x10, 0x20, 0x10, 0x08, 0x04, 0x02])  # a tick, 7 columns
BAR = 0x3E  # a column of the bar: dots 1-5


def cells(text):
    """The dot columns of text: 5 a character and a blank one."""
    return b''.join(bytes(GLYPHS[ord(c)]) + b'\0' for c in text)


TABLE = g.read_table()


def number(n):
    s = repr(n) if isinstance(n, float) else str(n)
    out = bytearray()
    for c in s.upper():
        out.append(0x10 + int(c) if c.isdigit() else {'.': 0x1A, 'E': 0x1B, '-': 0x1C}[c])
    return bytes(out) + b'\0'


ALIASES = {'X=0?': 'X_EQ_0', 'X≠0?': 'X_NE_0', 'X<0?': 'X_LT_0', 'X≤Y?': 'X_LE_Y', 'X<Y?': 'X_LT_Y',
           'X>Y?': 'X_GT_Y', 'X=Y?': 'X_EQ_Y', 'E^X': 'E_POW_X'}


def cmd(name):
    scode, code1, code2 = TABLE[ALIASES.get(name, name)]
    return bytes([code1, code2]) if code1 else bytes([code2])


def named(name, var):
    """STO "BX" and the like: the command's code for a name."""
    scode = TABLE[name][0]
    v = var.encode('ascii')
    return bytes([0xF1 + len(v), scode]) + v


def flag(name, n):
    return bytes([TABLE[name][2], n])


def lbl(n):
    return bytes([0x01 + n]) if n <= 14 else bytes([0xCF, n])


def gto(n):
    return bytes([0xB1 + n, 0]) if n <= 14 else bytes([0xD0, 0, n])


def xeq(n):
    return bytes([0xE0, 0, n])


def alpha(data):
    """CLA, then data appended 14 bytes at a time (a literal's first byte
    0x7F appends -- so a glyph column of 0x7F can't be taken for it)."""
    out = cmd('CLA')
    for i in range(0, len(data), 14):
        chunk = b'\x7f' + data[i:i + 14]
        out += bytes([0xF0 + len(chunk)]) + chunk
    return out


def at(y, x):
    return number(y) + number(x) + cmd('AGRAPH')


def text(y, x, s):
    """s at (y, x), 7 characters an AGRAPH (ALPHA holds 44 bytes)."""
    out = b''
    for i in range(0, len(s), 7):
        out += alpha(cells(s[i:i + 7])) + at(y, x + 6 * i)
    return out


def hline(y):
    return number(-y) + number(1) + cmd('PIXEL')


# Where things go: 41 characters of 6 dots across, a line of text every 8.
TITLE_Y, HEAD_Y = 1, 11
ROW_Y = [21 + 8 * k for k in range(8)] + [87, 95]
RULES = [9, 19, 85, 103]
SCORE_Y, CALC_Y = 105, 113
ITER_LAST, MS_LAST, OK_X = 1 + 6 * 16, 1 + 6 * 24, 153
BAR_X, BAR_W = 167, 81          # 1 .. 1M, 6 decades
DECADE = round(BAR_W / 6, 8)
NAMES = {1: 'SPIRO', 2: '3D SURFACE', 3: '8 QUEENS', 4: 'REAL MATH', 5: 'COMPLEX', 6: 'MATRIX',
         7: 'STATISTICS', 8: 'SOLVER', 9: 'INTEGRATOR', 10: 'ALPHA/BASE'}
ORDER = [3, 4, 5, 6, 7, 8, 9, 10, 1, 2]  # as BENCH's table: the calculation tests, then graphics
VARS = ['BX', 'BY', 'BN', 'BD', 'BI', 'BS', 'BC', 'BG', 'BP', 'BL', 'BK', 'BE', 'BF']


def sto(v):
    return named('STO', v)


def rcl(v):
    return named('RCL', v)


def reg(name, n):
    """A command on register n (or a suffix: 0xF3 = IND ST X)."""
    return cmd(name) + bytes([n])


def gxeq(name):
    """XEQ "name": 0x1E and the name as a string."""
    return bytes([0x1E, 0xF0 + len(name)]) + name.encode('ascii')


def ggto(name):
    """GTO "name": 0x1D and the name as a string."""
    return bytes([0x1D, 0xF0 + len(name)]) + name.encode('ascii')


def glbl(name):
    return bytes([0xC0, 0, 0xF1 + len(name), 0]) + name.encode('ascii')


# Registers BENCH never uses (directly, or indirectly: its tables start at 50),
# set by BTSET once BENCH knows the screen: the scale and where the pictures go.
R_SCALE, R_SPIRO_Y, R_SPIRO_X, R_OFF_X, R_OFF_Y, R_STEP, R_FRAME_H, R_FRAME_W, R_MEDIUM = range(20, 29)
# BENCH's own: the screen's size, "a big screen" (1/0), the test a row is for;
# per test i: ms per iteration (50+i), passed (70+i), iterations (600+i), the
# DM42's ms (590+i).
R_W, R_H, R_BIG, R_ROW = 46, 47, 87, 98

VARS = VARS + ['BQ', 'BM']


def begin():
    """Every entry's start: the locals, flags 34 and 35 kept in BF (1 and 2)
    for end() and clear meanwhile (AGRAPH ORs)."""
    p = b''
    for v in VARS:
        p += number(0) + named('LSTO', v)
    p += flag('FS_T', 34) + xeq(15) + flag('FS_T', 35) + xeq(16)
    return p + flag('CF', 34) + flag('CF', 35)


def end():
    p = rcl('BF') + number(2) + cmd('MOD') + cmd('X≠0?') + flag('SF', 34)
    p += rcl('BF') + number(2) + cmd('DIV') + cmd('IP') + cmd('X≠0?') + flag('SF', 35)
    return p + cmd('RTN')


def frame():
    """CLLCD, the title, rules, headings, the scale's marks."""
    p = cmd('CLLCD')
    title = 'FREE42 BENCHMARK V1.2.5'
    p += text(TITLE_Y, 1 + (250 - 6 * len(title)) // 2, title)
    for y in RULES:
        p += hline(y)
    p += text(HEAD_Y, 1, 'TEST') + text(HEAD_Y, ITER_LAST - 18, 'ITER')
    p += text(HEAD_Y, MS_LAST - 6, 'MS') + text(HEAD_Y, OK_X, 'OK')
    for label, value in (('100', 2), ('10K', 4)):
        centre = BAR_X + round(DECADE * value)
        p += text(HEAD_Y, max(BAR_X, centre - 3 * len(label) + 1), label)
    p += text(HEAD_Y, 250 - 12, '1M')
    for value in (2, 4):  # dotted lines at 100 and 10K
        x = BAR_X + round(DECADE * value)
        p += number(ROW_Y[0]) + sto('BK')
        p += lbl(40 + value)
        p += rcl('BK') + number(x) + cmd('PIXEL')
        p += number(2) + named('STO_ADD', 'BK')
        p += number(ROW_Y[-1] + 6) + rcl('BK') + cmd('X≤Y?') + gto(40 + value)
    return p


def program():
    p = bytearray()
    # BTAB: the whole table from BRES, after a run.
    p += glbl('BTAB')
    # Only between 250 x 122 and 400 x 240 (X>Y? RTN: returns when it's true).
    p += cmd('WIDTH') + number(250) + cmd('X>Y?') + cmd('RTN')
    p += cmd('HEIGHT') + number(122) + cmd('X>Y?') + cmd('RTN')
    p += cmd('WIDTH') + number(400) + cmd('X>Y?') + gto(17)
    p += cmd('HEIGHT') + number(240) + cmd('X>Y?') + gto(17) + cmd('RTN')
    # No BRES: BENCH hasn't run.
    p += lbl(17) + flag('SF', 25) + named('INDEX', 'BRES') + flag('FCC_T', 25) + gto(98)
    p += begin() + frame()

    # A row a test: its name here, the rest from BRES (LBL 10).
    for row, y in zip(ORDER, ROW_Y):
        p += text(y, 1, NAMES[row])
        p += number(row) + sto('BI') + number(y) + sto('BY') + xeq(10)

    # The totals: geometric means of the scores (each already x 1000), as BENCH's.
    p += text(SCORE_Y, 1, 'SCORE ') + number(SCORE_Y) + sto('BY')
    p += rcl('BS') + number(10) + cmd('DIV') + cmd('E^X')
    p += number(0.5) + cmd('ADD') + cmd('IP') + sto('BN') + number(1 + 6 * 6) + sto('BX') + xeq(26)
    p += text(SCORE_Y, 163, 'PASS ')
    p += rcl('BP') + sto('BN') + number(163 + 30) + sto('BX') + xeq(26)
    p += alpha(cells('/10')) + number(SCORE_Y) + rcl('BE') + cmd('AGRAPH')
    p += text(CALC_Y, 1, 'CALCULATION ') + number(CALC_Y) + sto('BY')
    p += rcl('BC') + number(8) + cmd('DIV') + cmd('E^X')
    p += number(0.5) + cmd('ADD') + cmd('IP') + sto('BN') + number(1 + 6 * 12) + sto('BX') + xeq(26)
    p += text(CALC_Y, 133, 'GRAPHICS ')
    p += rcl('BG') + number(2) + cmd('DIV') + cmd('E^X')
    p += number(0.5) + cmd('ADD') + cmd('IP') + sto('BN') + number(133 + 54) + sto('BX') + xeq(26)
    p += end()
    p += lbl(15) + number(1) + named('STO_ADD', 'BF') + cmd('RTN')
    p += lbl(16) + number(2) + named('STO_ADD', 'BF') + cmd('RTN')

    # BTHDR (from BENCH's LBL 62, after the graphics tests): the frame, on a
    # middle-sized screen only.
    p += glbl('BTHDR') + reg('RCL', R_MEDIUM) + cmd('X=0?') + cmd('RTN')
    p += begin() + frame() + end()

    # BTROW (from BENCH's LBL 63, after each test): test R98's row, from
    # BENCH's registers (BM = 1), on a middle-sized screen only.
    p += glbl('BTROW') + reg('RCL', R_MEDIUM) + cmd('X=0?') + cmd('RTN')
    p += begin() + number(1) + sto('BM') + reg('RCL', R_ROW) + sto('BI')
    for row in range(1, 11):
        p += rcl('BI') + number(row) + cmd('X=Y?') + gto(60 + row)
    p += end()
    for row, y in zip(ORDER, ROW_Y):
        p += lbl(60 + row) + text(y, 1, NAMES[row]) + number(y) + sto('BY') + gto(71)
    p += lbl(71) + xeq(10) + end()

    # BTSET (from BENCH once it knows the screen, R46 x R47, R87 = big): where
    # the test pictures go. BENCH's own numbers unless the screen is between
    # 250 x 122 and 400 x 240: then the 400 x 240 pictures scaled by the
    # biggest twentieth that fits (1/2 on the PX-42F), centred.
    p += glbl('BTSET')
    for r, v in ((R_SCALE, 1), (R_SPIRO_Y, 120), (R_SPIRO_X, 200), (R_OFF_X, 0), (R_OFF_Y, 0),
                 (R_STEP, 2), (R_FRAME_H, -240), (R_FRAME_W, -400), (R_MEDIUM, 0)):
        p += number(v) + reg('STO', r)
    p += reg('RCL', R_BIG) + cmd('X≠0?') + cmd('RTN')
    p += reg('RCL', R_W) + number(250) + cmd('X>Y?') + cmd('RTN')
    p += reg('RCL', R_H) + number(122) + cmd('X>Y?') + cmd('RTN')
    p += number(1) + reg('STO', R_MEDIUM)
    p += reg('RCL', R_W) + number(400) + cmd('DIV') + reg('RCL', R_H) + number(240) + cmd('DIV')
    p += cmd('X>Y?') + cmd('SWAP')  # the smaller
    p += number(20) + cmd('MUL') + cmd('IP') + number(20) + cmd('DIV') + reg('STO', R_SCALE)
    for r_off, r_size, full in ((R_OFF_X, R_W, 400), (R_OFF_Y, R_H, 240)):
        p += reg('RCL', r_size) + number(full) + reg('RCL_MUL', R_SCALE) + cmd('SUB')
        p += number(2) + cmd('DIV') + cmd('IP') + reg('STO', r_off)
    for r, v, r_off in ((R_SPIRO_Y, 120, R_OFF_Y), (R_SPIRO_X, 200, R_OFF_X)):
        p += number(v) + reg('RCL_MUL', R_SCALE) + reg('RCL_ADD', r_off) + reg('STO', r)
    p += number(2) + reg('RCL_MUL', R_SCALE) + reg('STO', R_STEP)
    p += reg('RCL', R_H) + cmd('CHS') + reg('STO', R_FRAME_H)
    p += reg('RCL', R_W) + cmd('CHS') + reg('STO', R_FRAME_W) + cmd('RTN')

    # BTSPI and BT3D: SPIRO and 3D SURFACE (BENCH's LBL 11, 12; LBL 61 its
    # frame, LBL 28 its function) step for step, scaled by BTSET's numbers:
    # the frame at the screen's edges; SPIRO's radii scaled, its centre moved,
    # its answer (their sum) scaled back; 3D's heights (55 x f), each row's
    # base and left end scaled and moved, a point's step across scaled -- its
    # answer, the dots drawn, stays: hidden or not is decided on the scaled
    # heights, in the same order. Where BENCH has a number in a loop, a
    # register: 10% slower on the Mac's Plus42 than the number, 1-2% of a test.
    # Their local labels are BENCH's + 60.
    MUL, DIV, SUB, ADD, SWAP, ENTER, PIXEL = (cmd(c) for c in ('MUL', 'DIV', 'SUB', 'ADD', 'SWAP', 'ENTER', 'PIXEL'))
    IND_X, IND_Y = 0xF3, 0xF2
    p += glbl('BTSPI') + cmd('CLLCD') + xeq(89)
    p += number(1100) + reg('STO', 1) + cmd('PI') + number(8) + MUL + reg('RCL', 1) + DIV + reg('STO', 2)
    p += number(0) + reg('RCL', 2) + cmd('COMPLEX') + cmd('E^X') + named('STO', 'BW1')
    p += number(0) + reg('RCL', 2) + number(-0.75) + MUL + cmd('COMPLEX') + cmd('E^X') + named('STO', 'BW2')
    p += number(37.5) + reg('RCL_MUL', R_SCALE) + named('STO', 'BU')
    p += number(75) + reg('RCL_MUL', R_SCALE) + named('STO', 'BV')
    p += lbl(81) + named('RCL', 'BU') + named('RCL_MUL', 'BW1') + named('STO', 'BU')
    p += named('RCL', 'BV') + named('RCL_MUL', 'BW2') + named('STO', 'BV')
    p += named('RCL_ADD', 'BU') + cmd('COMPLEX')
    p += reg('RCL', R_SPIRO_Y) + SWAP + SUB + SWAP + reg('RCL', R_SPIRO_X) + ADD + PIXEL
    p += reg('DSE', 1) + gto(81)
    p += named('RCL', 'BU') + named('RCL_ADD', 'BV') + cmd('COMPLEX') + ADD + reg('RCL_DIV', R_SCALE)
    p += named('CLV', 'BU') + named('CLV', 'BV') + named('CLV', 'BW1') + named('CLV', 'BW2') + cmd('RTN')

    p += glbl('BT3D') + cmd('CLLCD') + xeq(89)
    p += number(200.31) + reg('STO', 1)
    p += lbl(82) + reg('RCL', 1) + cmd('IP') + number(255) + SUB + number(55) + DIV + number(4) + MUL
    p += xeq(88) + reg('RCL', 1) + cmd('IP') + SWAP + reg('STO', IND_Y) + reg('ISG', 1) + gto(82)
    p += number(320.34) + reg('STO', 1)
    p += lbl(83) + reg('RCL', 1) + cmd('IP') + number(330) + SUB + number(2.5) + DIV
    p += xeq(88) + number(55) + MUL + reg('RCL_MUL', R_SCALE)
    p += reg('RCL', 1) + cmd('IP') + SWAP + reg('STO', IND_Y) + reg('ISG', 1) + gto(83)
    p += number(400.58) + reg('STO', 1) + number(999)
    p += lbl(84) + reg('STO', 0x80 + 1) + reg('ISG', 1) + gto(84)
    p += number(0) + reg('STO', 10) + number(0.02) + reg('STO', 2)
    p += lbl(85) + reg('RCL', 2) + cmd('IP') + number(320) + ADD + reg('RCL', IND_X) + reg('STO', 3)
    p += reg('RCL', 2) + cmd('IP') + number(5) + MUL + number(186) + SWAP + SUB
    p += reg('RCL_MUL', R_SCALE) + reg('RCL_ADD', R_OFF_Y) + reg('STO', 7)
    p += reg('RCL', 2) + cmd('IP') + number(6) + MUL + number(30) + ADD
    p += reg('RCL_MUL', R_SCALE) + reg('RCL_ADD', R_OFF_X) + reg('STO', 9)
    p += reg('RCL', 2) + cmd('IP') + number(3) + MUL + number(400.999) + ADD + reg('STO', 8)
    p += number(200.31) + reg('STO', 5)
    p += lbl(86) + reg('RCL', 0x80 + 5) + reg('RCL_MUL', 3) + reg('RCL', 7) + SWAP + SUB
    p += reg('RCL', 0x80 + 8) + cmd('X≤Y?') + gto(87)
    p += SWAP + reg('STO', 0x80 + 8) + reg('RCL', 9) + PIXEL + number(1) + reg('STO_ADD', 10)
    p += lbl(87) + reg('ISG', 8) + cmd('CLX') + reg('RCL', R_STEP) + reg('STO_ADD', 9)
    p += reg('ISG', 5) + gto(86) + reg('ISG', 2) + gto(85)
    p += reg('RCL', 10) + cmd('RTN')
    # LBL 88: f(x) = e^(-x^2 / 9) cos 1.7x (radians: BENCH runs in RAD).
    p += lbl(88) + ENTER + cmd('SQUARE') + number(-9) + DIV + cmd('E^X') + SWAP + number(1.7) + MUL
    p += cmd('COS') + MUL + cmd('RTN')
    # LBL 89: the frame.
    p += lbl(89) + number(-1) + ENTER + number(1) + PIXEL + reg('RCL', R_FRAME_H) + ENTER + number(1) + PIXEL
    p += number(1) + ENTER + number(-1) + PIXEL + number(1) + ENTER + reg('RCL', R_FRAME_W) + PIXEL + cmd('RTN')

    # LBL 10: row BI at height BY.
    p += lbl(10)
    p += number(1) + xeq(18)
    p += number(0.5) + cmd('ADD') + cmd('IP') + sto('BN') + number(ITER_LAST) + sto('BX') + xeq(20)
    p += number(2) + xeq(18)
    p += number(100) + cmd('MUL') + number(0.5) + cmd('ADD') + cmd('IP') + sto('BN')
    p += number(MS_LAST) + sto('BX') + xeq(22)
    p += number(4) + xeq(18) + cmd('X=0?') + gto(11)
    p += number(1) + named('STO_ADD', 'BP') + alpha(CHECK) + gto(12)
    p += lbl(11) + alpha(cells('!'))
    p += lbl(12) + rcl('BY') + number(OK_X) + cmd('AGRAPH')
    # Its score: into the sums (logs), and the bar.
    p += number(3) + xeq(18) + cmd('LN')
    p += named('STO_ADD', 'BS')
    p += number(2) + rcl('BI') + cmd('X>Y?') + gto(13)
    p += cmd('RDN') + cmd('RDN') + named('STO_ADD', 'BG') + gto(14)
    p += lbl(13) + cmd('RDN') + cmd('RDN') + named('STO_ADD', 'BC')
    p += lbl(14) + number(10) + cmd('LN') + cmd('DIV')  # log10 of the score
    p += number(DECADE) + cmd('MUL') + number(0.5) + cmd('ADD') + cmd('IP')
    p += cmd('X<0?') + number(0) + sto('BL')  # below 1: no bar (the 0 only when X<0)
    p += number(BAR_W) + cmd('X<Y?') + sto('BL')  # past 1M: the whole width
    p += number(BAR_X) + sto('BX') + xeq(23)
    p += cmd('RTN')

    # LBL 18: test BI's value X (1 iterations, 2 ms, 3 score, 4 passed):
    # BRES's column X, or with BM from BENCH's registers.
    p += lbl(18) + sto('BQ') + rcl('BM') + cmd('X≠0?') + gto(52)
    p += rcl('BI') + rcl('BQ') + cmd('STOIJ') + cmd('RCLEL') + cmd('RTN')
    p += lbl(52)
    for k, label in ((1, 54), (2, 55), (3, 53)):
        p += rcl('BQ') + number(k) + cmd('X=Y?') + gto(label)
    p += number(70) + gto(56)
    p += lbl(54) + number(600) + gto(56)
    p += lbl(55) + number(50)
    p += lbl(56) + named('RCL_ADD', 'BI') + reg('RCL', 0xF3) + cmd('RTN')
    p += lbl(53) + rcl('BI') + number(590) + cmd('ADD') + reg('RCL', 0xF3) + sto('BQ')
    p += rcl('BI') + number(50) + cmd('ADD') + reg('RCL', 0xF3)
    p += rcl('BQ') + cmd('SWAP') + cmd('DIV') + number(1000) + cmd('MUL') + cmd('RTN')

    # LBL 20: BN, a whole number, right-aligned: its last digit at BX.
    p += lbl(20) + xeq(28) + rcl('BN') + cmd('X≠0?') + gto(20) + cmd('RTN')
    # LBL 28: BN's last digit at BX; BX one place left, BN a digit shorter.
    p += lbl(28) + rcl('BN') + number(10) + cmd('MOD') + sto('BD') + xeq(21)
    p += number(6) + named('STO_SUB', 'BX')
    p += rcl('BN') + number(10) + cmd('DIV') + cmd('IP') + sto('BN') + cmd('RTN')
    # LBL 22: BN / 100 with two decimals, its last digit at BX.
    p += lbl(22) + xeq(28) + xeq(28) + alpha(cells('.')) + xeq(29)
    p += number(6) + named('STO_SUB', 'BX') + xeq(20) + cmd('RTN')
    # LBL 26: BN left-aligned from BX; BE where the next character goes.
    p += lbl(26) + number(1) + sto('BK') + rcl('BN') + cmd('X=0?') + gto(27)
    p += cmd('LOG') + cmd('IP') + number(1) + cmd('ADD') + sto('BK')
    p += lbl(27) + rcl('BK') + number(6) + cmd('MUL') + rcl('BX') + cmd('ADD') + sto('BE')
    p += rcl('BK') + number(1) + cmd('SUB') + number(6) + cmd('MUL') + named('STO_ADD', 'BX')
    p += xeq(20) + cmd('RTN')
    # LBL 21: digit BD at (BY, BX).
    p += lbl(21)
    for d in range(10):
        p += rcl('BD') + number(d) + cmd('X=Y?') + gto(30 + d)
    p += cmd('RTN')
    for d in range(10):
        p += lbl(30 + d) + alpha(cells(str(d))) + gto(29)
    # LBL 29: ALPHA at (BY, BX).
    p += lbl(29) + rcl('BY') + rcl('BX') + cmd('AGRAPH') + cmd('RTN')
    # LBL 23: a bar BL dots long from BX: 6 at a time, then one at a time.
    p += lbl(23) + rcl('BL') + number(6) + cmd('X>Y?') + gto(24)
    p += alpha(bytes([BAR] * 6)) + xeq(29) + number(6) + named('STO_ADD', 'BX')
    p += number(6) + named('STO_SUB', 'BL') + gto(23)
    p += lbl(24) + rcl('BL') + cmd('X=0?') + cmd('RTN')
    p += alpha(bytes([BAR])) + xeq(29) + number(1) + named('STO_ADD', 'BX')
    p += number(1) + named('STO_SUB', 'BL') + gto(24)

    p += lbl(98) + bytes([0xF0 + 15]) + b'RUN BENCH FIRST' + cmd('AVIEW')
    p += bytes([0xC0, 0, 0x0D])
    return bytes(p)


def replace_once(raw, old, new):
    if raw.count(old) != 1:
        sys.exit('BENCH.raw: %s found %d times, not once' % (old.hex(), raw.count(old)))
    return raw.replace(old, new)


def bench2():
    """BENCH.raw with BENCH2's changes, none to what a test does on a screen
    BENCH knew."""
    raw = open(BENCH, 'rb').read()
    ENTER, SWAP, SUB, ADD, MUL, PIXEL = (cmd(c) for c in ('ENTER', 'SWAP', 'SUB', 'ADD', 'MUL', 'PIXEL'))
    edits = [
        # The name: both can be in memory.
        (glbl('BENCH'), glbl('BENCH2')),
        # Once the screen's size is known (LBL J): BTSET.
        (lbl_alpha('J') + reg('RCL', R_BIG) + cmd('X=0?'),
         lbl_alpha('J') + gxeq('BTSET') + reg('RCL', R_BIG) + cmd('X=0?')),
        # The graphics tests (LBL 11 SPIRO, LBL 12 3D SURFACE) on a middle-sized
        # screen: their scaled copies, BTSPI and BT3D (GTO: their RTN returns
        # to BENCH's XEQ). Anywhere else they run as 1.2.5's, a test only two
        # steps longer.
        (lbl(11) + cmd('CLLCD') + xeq(61),
         lbl(11) + reg('RCL', R_MEDIUM) + cmd('X≠0?') + ggto('BTSPI') + cmd('CLLCD') + xeq(61)),
        (lbl(12) + cmd('CLLCD') + xeq(61),
         lbl(12) + reg('RCL', R_MEDIUM) + cmd('X≠0?') + ggto('BT3D') + cmd('CLLCD') + xeq(61)),
        # After each graphics test, its picture a second: big screens and middle.
        (reg('RCL', R_BIG) + cmd('X≠0?') + cmd('PSE'),
         reg('RCL', R_BIG) + reg('RCL_ADD', R_MEDIUM) + cmd('X≠0?') + cmd('PSE')),
        # The table as it goes: LBL 62 its frame, LBL 63 a test's row.
        (lbl(62) + reg('RCL', R_BIG), lbl(62) + gxeq('BTHDR') + reg('RCL', R_BIG)),
        (lbl(63) + reg('STO', R_ROW), lbl(63) + reg('STO', R_ROW) + gxeq('BTROW')),
        # The end, after the score's AVIEW: PSE, then the whole table. The PSE
        # lets the display size BENCH has just put back (SETDS) take effect
        # first: a size change redraws the stack (display_alloc() drops
        # graphics), and on the PX-42F it happens at the next refresh -- after
        # the program, over the table, without the pause. BENCH waits the same
        # way for its SETDS at the start.
        (named('CLV', 'BREGS') + cmd('AVIEW') + cmd('RTN'),
         named('CLV', 'BREGS') + cmd('AVIEW') + cmd('PSE') + gxeq('BTAB') + cmd('RTN')),
    ]
    for old, new in edits:
        raw = replace_once(raw, old, new)
    return raw


def lbl_alpha(c):
    """LBL A-J, a-e."""
    return bytes([0xCF, 0x66 + ord(c) - ord('A') if c.isupper() else 0x7B + ord(c) - ord('a')])


def main():
    code = bench2() + program()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'wb') as f:
        f.write(code)
    print('%s: %d bytes' % (os.path.relpath(OUT), len(code)))


if __name__ == '__main__':
    main()
