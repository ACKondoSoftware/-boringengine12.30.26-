"""Boring! 1.x Engine by Kondo Solutions — unofficial fan recreation (1989 exhibition-inspired graphics).

Original game: Super Mario Bros. (c) 1985 Nintendo. All credit for the original
game and its characters goes to Nintendo. Not affiliated with or endorsed by Nintendo.

Run:
    python -m pip install pygame-ce
    python boring_engine1.x.py

Controls: arrows move, Z/Space jump, X run/fire.
          Player 2: WASD + F (jump) + G (fire).
          M toggles music. ESC returns to menu.
FILES = OFF: all visuals and sound are built in memory, no external artwork,
image imports, or runtime file lookups. Art direction is a retro Mario Forever-
inspired recreation; TCRF Mario_Forever could not be inspected. No original
Mario Forever graphics have been imported. Goomba palette and pixel rows derive
from the supplied picture, credited on that sheet to RandomTalkingBush (rip)
and its unnamed editor (edits).
HUD imagery was recreated as code-native pixel masks from the supplied HUD
reference. It displays actual lives, time, score, coins and cumulative star,
power-up and death counts. The center box indicates current equipped power
(not an inventory or reserve-item system).
Music and game logic retain the supplied project's existing implementation.
Thunder Engine-inspired Python 2D runtime: Engine, Module, Actor/Component,
Transform, Camera, Scene, ResourceSystem, RenderSystem, AudioSystem and
PhysicsSystem. Architectural reference: https://github.com/thunder-engine/thunder
and https://docs.thunderengine.org/en/reference/engine.html (Thunder Engine,
Apache-2.0). This is an independent, game-specific reimplementation of the
relevant concepts, not a full port of the upstream C++/AngelScript engine.
No Thunder binaries, external graphics, or original Mario Forever music
are shipped.
Boring! 1.x Engine: built-in course editor. Edit tiles/enemies, drag to paint,
right-click erases, arrow keys/wheel scroll, Ctrl+Z/Y undo/redo, F5 playtest.
ESC returns to editor or the title. Courses remain in RAM unless explicitly saved. Ctrl+S / Save As writes
a .kengine course; Ctrl+O / Open restores one. KENGINE v1 is validated JSON
rather than executable code. FILES = OFF applies to art/audio resources;
course files are read/written only when requested in the editor.
F2 switches between Maker-style gameplay HUD and the beta HUD.

 All game resources are generated in RAM (FILES = OFF).

"""
import math, array, random, sys, json, os, tempfile
from pathlib import Path
import pygame as pg

W, H, T, FPS = 256, 240, 16, 60

FILES = False
ENGINE = "Boring! 1.x Engine"
STUDIO = "Kondo Solutions"
TITLE = f"{ENGINE} by {STUDIO}"
CREDIT = "(C) AC KONDO 1999-2027"
NINTENDO_CREDIT = "Original game and characters: Nintendo"

# ---- SMB1 base physics -------------------------------------------------
WALK_ACCEL, RUN_ACCEL, SKID_DECEL = 0.09, 0.14, 0.34
WALK_MAX, RUN_MAX = 1.55, 2.65
GRAVITY, GRAVITY_WATER = 0.28, 0.08
JUMP_V, JUMP_CUT, MAX_FALL, SWIM_V = -6.2, -1.8, 7.0, -2.3
ENEMY_SPEED, SHELL_SPEED, STOMP_BOUNCE = 0.55, 4.0, -3.6
INV_FRAMES, TIME_TICK, START_TIME, LEVEL_W = 120, 24, 400, 212

pg.mixer.pre_init(22050, -16, 1, 512, allowedchanges=0)
pg.init()
screen = pg.display.set_mode((768, 720), pg.RESIZABLE)
pg.display.set_caption(TITLE)
s = pg.Surface((W, H))
clock = pg.time.Clock()
font = pg.font.Font(None, 13)

# Exhibition-era-inspired artwork, drawn from scratch with a small SNES-like palette.
PAL = {'K':(42,32,43),'R':(211,51,38),'r':(130,26,33),'H':(255,111,70),
       'B':(178,43,34),'b':(102,28,40),'S':(255,204,150),'s':(222,144,88),
       'W':(255,248,220),'D':(110,65,40),'Y':(255,210,62),'E':(56,52,66)}
SMALL = [
'    KKKKKK      ','   KHRRRRRK     ','  KHRRRRRRRK    ','  KRRRRRRRRRK   ',
'   KDDSSKSKKK   ','  KDSDSSKSSSK   ','  KDSDSSSSSSSK  ','   KDSSKKKKKK   ',
'    KSSSSSK     ','   KWBWWBKK     ','  KWWBRBBKWK    ','  KWWBYBBYKK    ',
'   KKRBBBK      ','    KBBBK       ','   KDK KDK      ','  KDDK KDDK     ']
BIG = [
'    KKKKKK      ','   KHRRRRRK     ','  KHRRRRRRRK    ','  KHRRRRRRRRK   ',
'  KRRRRRRRRRRK  ','   KDDSSKKKKK   ','   KDSDSSKSSK   ','  KDSDSSSKSSSK  ',
'  KDSDSSSSSSSK  ','   KDSSSKKKKKK  ','    KSSSSSSK    ','    KSSSSSK     ',
'   KKWRRWKK     ','  KWWBRRBWWK    ',' KWW WBRBWWWK   ',' KWW WBRBWWWK   ',
' KWWKBYBBYKWK   ','  KKKBRRBBKK    ','    KBRRBBK     ','    KBBBBBK     ',
'   KBBBKBBBK    ','   KBBK KBBK    ','   KBK  KBBK    ','  KDDK  KDDK    ',
' KDDK   KDDDK   ','KDDDK   KDDDDK  ','KKKKK   KKKKKK  ','                 ']
GOOMBA = ['     KKKKKK     ','   KKDDDDDDKK   ','  KDSSSSSSDDDK  ',' KDSSSSSSSSDDDK ',
'KDSDKKDDKKSDDDDK','KDSDWKDDKWSKDDDK','KDDDWKDDKWDDDDDK',' KDDDDDDDDDDDDK ',
'  KKKSSSSSKKKK  ','    KSSSSSK     ','  KDDK  KDDK    ',' KDDDK  KDDDDK  ',' KKKKK  KKKKKK  ']
def sprite(rows, pal=PAL):
    a=pg.Surface((max(map(len,rows)),len(rows)),pg.SRCALPHA)
    for y,row in enumerate(rows):
        for x,ch in enumerate(row):
            if ch in pal:a.set_at((x,y),pal[ch])
    return a
GREEN={**PAL,'R':(36,168,70),'r':(18,98,48),'H':(135,225,102),'B':(37,151,67),'b':(20,88,51)}
FIRE={**PAL,'R':(255,245,220),'r':(169,147,126),'H':(255,255,255)}
FIRE_GREEN={**GREEN,'R':(255,245,220),'r':(169,147,126),'H':(255,255,255)}
mario=sprite(SMALL)
luigi=sprite(SMALL,GREEN)
big_mario=sprite(BIG)
big_luigi=sprite(BIG,GREEN)
fire_mario=sprite(BIG,FIRE)
fire_luigi=sprite(BIG,FIRE_GREEN)
# User-supplied beta Goomba sprites; source sheet credits RandomTalkingBush
# (sprite rip) and its unnamed editor. Embedded in this single Python file.
BETA_GOOMBA_PALETTE=[(0, 0, 0, 0), (111, 0, 0, 255), (186, 37, 2, 255), (193, 59, 40, 255), (0, 0, 0, 255), (162, 86, 0, 255), (200, 108, 0, 255), (252, 216, 188, 255), (255, 255, 255, 255), (171, 171, 171, 255), (203, 97, 86, 255), (204, 69, 0, 255), (242, 146, 66, 255), (50, 50, 50, 255), (122, 122, 122, 255), (93, 82, 93, 255), (64, 0, 0, 255), (218, 119, 77, 255), (241, 174, 111, 255), (139, 97, 93, 255), (255, 144, 0, 255), (166, 114, 66, 255), (83, 70, 0, 255), (73, 142, 72, 255), (84, 91, 1, 255), (117, 155, 0, 255), (0, 255, 0, 255), (0, 160, 0, 255), (56, 148, 55, 255), (224, 255, 233, 255), (139, 122, 0, 255), (0, 118, 0, 255), (0, 72, 0, 255), (0, 13, 39, 255), (37, 0, 37, 255), (129, 63, 56, 255), (223, 164, 160, 255), (87, 49, 0, 255), (54, 28, 0, 255), (0, 255, 115, 255)]
BETA_GOOMBA_ROWS=(
    (
        (0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0),
        (0, 0, 0, 0, 1, 2, 3, 1, 1, 1, 4, 5, 0, 0, 0, 0),
        (0, 0, 4, 4, 1, 2, 4, 4, 4, 1, 6, 7, 5, 0, 0, 0),
        (0, 0, 2, 8, 4, 4, 9, 10, 10, 2, 11, 12, 2, 1, 0, 0),
        (0, 13, 8, 8, 9, 14, 8, 8, 8, 10, 2, 2, 2, 1, 0, 0),
        (15, 2, 8, 8, 16, 1, 9, 8, 8, 10, 2, 2, 2, 2, 1, 0),
        (0, 2, 2, 7, 7, 17, 8, 17, 17, 2, 2, 2, 2, 2, 1, 0),
        (0, 1, 11, 18, 5, 5, 5, 18, 18, 12, 11, 2, 2, 2, 19, 0),
        (0, 13, 20, 9, 5, 5, 5, 14, 14, 21, 20, 11, 22, 22, 0, 0),
        (0, 23, 1, 6, 20, 20, 20, 6, 6, 6, 24, 25, 26, 27, 28, 29),
        (0, 0, 26, 16, 5, 20, 20, 20, 20, 30, 8, 26, 26, 27, 31, 0),
        (0, 13, 4, 31, 32, 4, 4, 4, 4, 32, 26, 26, 27, 4, 0, 0),
        (0, 0, 0, 33, 13, 13, 0, 0, 0, 0, 34, 34, 0, 0, 0, 0),
    ),
    (
        (0, 0, 0, 0, 0, 0, 16, 16, 16, 16, 0, 0, 0, 0, 0, 0),
        (0, 0, 0, 0, 1, 2, 2, 1, 1, 1, 4, 5, 0, 0, 0, 0),
        (0, 4, 4, 4, 3, 2, 4, 4, 4, 1, 6, 7, 5, 5, 0, 0),
        (0, 2, 9, 9, 4, 4, 9, 19, 19, 2, 11, 18, 2, 2, 35, 0),
        (13, 8, 8, 8, 9, 14, 8, 8, 8, 10, 2, 2, 2, 2, 1, 0),
        (2, 8, 8, 8, 7, 36, 8, 8, 8, 10, 2, 2, 2, 2, 2, 1),
        (2, 2, 8, 8, 1, 3, 9, 17, 17, 2, 2, 2, 2, 2, 2, 1),
        (1, 11, 18, 18, 6, 6, 6, 18, 18, 11, 11, 2, 2, 2, 2, 35),
        (13, 20, 9, 9, 5, 5, 5, 9, 9, 21, 20, 11, 5, 5, 22, 0),
        (32, 5, 6, 6, 20, 20, 20, 6, 6, 5, 30, 30, 27, 27, 27, 23),
        (29, 27, 1, 1, 5, 20, 20, 20, 20, 30, 8, 26, 26, 26, 27, 31),
        (15, 32, 31, 31, 32, 37, 38, 16, 16, 31, 39, 26, 27, 27, 4, 0),
        (0, 0, 4, 4, 4, 4, 0, 0, 0, 13, 4, 4, 0, 0, 0, 0),
    ),
)
def plot_beta_goomba(rows):
    surface=pg.Surface((16,13),pg.SRCALPHA)
    for y,line in enumerate(rows):
        for x,index in enumerate(line):
            if index:
                surface.set_at((math.floor(x),math.floor(y)),BETA_GOOMBA_PALETTE[index])
    return surface
GOOMBA_WALK=tuple(plot_beta_goomba(rows) for rows in BETA_GOOMBA_ROWS)
GOOMBA_RIGHT=tuple(pg.transform.flip(im,True,False) for im in GOOMBA_WALK)
goomba=GOOMBA_WALK[0]
def draw_beta_goomba(target,x,y,tick,velocity):
    # 8 walking steps per second; sine selects alternating foot poses.
    phase=math.sin(math.tau*(tick/15.0))
    frame=int(phase<0)
    bank=GOOMBA_RIGHT if velocity>0 else GOOMBA_WALK
    target.blit(bank[frame],(math.floor(x),math.floor(y)))

PLAYER_ART={(0,False):mario,(0,True):luigi,(1,False):big_mario,(1,True):big_luigi,(2,False):fire_mario,(2,True):fire_luigi}
def player_art(p):
    im=PLAYER_ART[(p.power,bool(p.luigi))]
    im=pg.transform.scale(im,(16,30 if p.power else 16))
    return pg.transform.flip(im,p.face<0,False)
KOOPA_PALETTE={'K':(39,42,48),'G':(72,166,69),'g':(29,101,64),'H':(166,230,112),'Y':(255,218,121),'D':(203,139,63),'W':(255,250,221),'E':(55,46,49)}
KOOPA=['       KKKK     ','      KYWWKK    ','      KYWEWKK   ','      KYWWYYK   ',
'  KKKKKYYYYYK   ',' KHHGGKYYYYK    ','KHGgHHGKYYK     ','KHGHHGGKYYK     ',
'KGGGGGGKYDK     ',' KGGGGKYYDK     ','  KKKKYYYYK     ','   KYYK KYK     ','  KDDK  KDDK    ']
SHELL=['                ','                ','                ','     KKKKK      ','   KKHHGGGKK    ',
'  KHGGHGGGGGK   ',' KHGgGGgGGGGGK  ',' KGGGGGGGGGGGK  ',' KGGgGGgGGGGGK  ',
' KKKKKKKKKKKKK  ',' KYYYYYYYYYYYK  ','  KKKKKKKKKKK   ','                ']
koopa=sprite(KOOPA,KOOPA_PALETTE)
shell=sprite(SHELL,KOOPA_PALETTE)

def backdrop(theme):
    im=pg.Surface((W,H))
    hues={'overworld':((105,182,232),(135,202,241)),
          'sky':((106,164,233),(169,213,247)),
          'water':((30,91,175),(67,150,218)),
          'castle':((35,27,54),(63,45,72)),
          'underground':((25,35,57),(46,67,88))}
    a,b=hues[theme];im.fill(a)
    for i in range(1,5):
        c=tuple(round(x+(y-x)*i/4) for x,y in zip(a,b))
        pg.draw.rect(im,c,(0,40+i*38,W,38))
    if theme in ('castle','underground'):
        for yy in range(48,H,16):
            for xx in range(-16,W,32):
                x=xx+(yy//16%2)*16
                pg.draw.rect(im,a,(x,yy,30,14),1)
    return im
BACKDROPS={k:backdrop(k) for k in ('overworld','sky','water','castle','underground')}
class ResourceSystem:
    """Named memory resources only; no filesystem resource loaders."""
    def __init__(self):
        self.cache={}
    def get(self,key,factory):
        if key not in self.cache:self.cache[key]=factory()
        return self.cache[key]
    def clear(self):self.cache.clear()
RESOURCES=ResourceSystem()
TILE_CACHE=RESOURCES.get('tiles',dict)
def tile_art(k,theme):
    key=(k,theme)
    if key in TILE_CACHE:return TILE_CACHE[key]
    im=pg.Surface((16,16)); r=lambda c,x,y,w,h:pg.draw.rect(im,c,(x,y,w,h))
    outline=(57,43,44)
    if k.startswith('pipe'):
        im.fill((31,103,59))
        for x in range(16):
            ix=x+(16 if k=='pipeR' else 0)
            color=(164,228,99) if 4<=ix<10 else (96,187,73) if ix<23 else (36,127,65)
            r(color,x,0,1,16)
        r(outline,0,0,16,1);r((208,243,138),0,1,16,2)
        r((21,89,55),0,5,16,2)
        if k=='pipeL':r(outline,0,0,1,16)
        else:r(outline,15,0,1,16)
    elif k=='ground' and theme in ('overworld','sky','water'):
        im.fill((159,105,58))
        for y in range(5,16):
            for x in range(16):
                wave=math.sin((x+y)*math.pi/3.0)+math.cos((x-y)*math.pi/4.0)
                shade=int(12*wave)
                im.set_at((x,y),(max(0,172+shade),max(0,111+shade),max(0,58+shade//2)))
        r((27,103,45),0,0,16,5)
        for x in range(16):
            wave=math.sin(x*math.tau/8)
            h=3+(1 if wave>.25 else 0)
            r((86,181,52),x,0,1,h)
            r((172,231,93),x,0,1,1)
            if wave<-.6:r((49,136,45),x,4,1,2)
    elif k in ('?','M','star','life','used'):
        im.fill(outline)
        fill=(185,132,76) if k=='used' else (249,205,100)
        r(fill,1,1,14,14);r((255,245,169),2,2,12,1)
        r((177,119,51),2,13,12,1);r((177,119,51),13,2,1,11)
        for x,y in ((2,2),(12,2),(2,12),(12,12)):r((99,69,46),x,y,1,1)
        if k!='used':
            for x,y,w,h in ((5,4,6,2),(9,6,2,3),(7,8,4,2),(7,11,2,2)):
                r(outline,x,y,w,h)
    else:
        stone=theme in ('castle','underground') or k=='step'
        base=(137,150,169) if stone else (209,101,55)
        im.fill((49,43,61) if stone else (100,49,38))
        for y in (0,8):
            for x in ((0,8) if y==0 else (-4,4,12)):
                r(base,x+1,y+1,7,7)
                r(tuple(min(255,v+43) for v in base),x+1,y+1,7,1)
                r(tuple(max(0,v-37) for v in base),x+1,y+7,7,1)
    TILE_CACHE[key]=im;return im

def tone(notes):
    if not pg.mixer.get_init():
        return None
    a = array.array('h')
    for hz, d in notes:
        n = int(22050 * d)
        for i in range(n):
            env = 1 - i / n
            a.append(int(2800 * env * (1 if math.sin(2 * math.pi * hz * i / 22050) > 0 else -1)))
    return pg.mixer.Sound(buffer=a)

sounds = {k: tone(v) for k, v in {
    'jump': [(330, .05), (660, .09)], 'coin': [(988, .06), (1319, .12)],
    'stomp': [(150, .09)], 'grow': [(330, .05), (440, .05), (660, .1)],
    'die': [(440, .12), (330, .12), (165, .25)], 'fire': [(700, .05), (250, .06)],
    'win': [(523, .12), (659, .12), (784, .12), (1047, .3)]}.items()}

def sound(k):
    snd = sounds.get(k)
    if snd:
        snd.play()

# Original GBC-flavoured score, synthesized in RAM.
SCORE = {
 'menu': ([60,64,67,72,69,67,64,62,65,69,74,72,67,64,62,55], [48,48,45,45,50,50,43,43], .19),
 'overworld': ([72,76,79,76,74,77,81,77,76,74,72,67,69,71,74,67], [48,48,53,53,45,45,55,55], .145),
 'underground': ([48,55,51,58,50,57,53,60,48,55,51,58,46,53,50,55], [36,36,38,38,36,36,34,34], .17),
 'water': ([72,76,79,76,74,71,69,72,77,81,84,81,79,74,71,67], [48,48,45,45,53,53,55,55], .24),
 'sky': ([79,81,84,88,86,84,81,79,77,79,81,84,83,81,79,74], [48,48,45,45,53,53,55,55], .14),
 'castle': ([48,49,55,54,48,51,57,56,46,47,53,52,43,46,49,47], [36,36,36,36,34,34,31,31], .13),
 'star': ([72,79,76,81,74,81,77,83,76,83,79,84,77,84,81,86], [48,48,50,50,52,52,53,53], .10),
}

def build_music(name, fast=False):
    if not pg.mixer.get_init():
        return None
    rate = pg.mixer.get_init()[0]
    lead, bass, beat = SCORE[name]
    beat *= .76 if fast else 1
    n = int(rate * beat)
    samples = array.array('h')
    for j, note in enumerate(lead):
        f = 440 * 2 ** ((note - 69) / 12)
        b = 440 * 2 ** ((bass[j // 2] - 69) / 12)
        for i in range(n):
            t = i / rate
            env = min(1, i / 90, (n - i) / 180)
            pulse = 1 if (t * f) % 1 < .25 else -1
            tri = 4 * abs((t * b) % 1 - .5) - 1
            drum = (1 if (i * 73 % 127) < 63 else -1) * max(0, 1 - t / .035) if j % 2 == 0 else 0
            samples.append(int(env * (1100 * pulse + 900 * tri + 350 * drum)))
    return pg.mixer.Sound(buffer=samples)

music_cache = RESOURCES.get('music',dict)
music_key = None
music_enabled = True
music_channel = pg.mixer.Channel(0) if pg.mixer.get_init() else None
if music_channel:
    pg.mixer.set_reserved(1)

def music(name, fast=False):
    global music_key
    key = (name, fast) if music_enabled and name else None
    if key == music_key:
        return
    music_key = key
    if not music_channel:
        return
    music_channel.stop()
    if key:
        if key not in music_cache:
            music_cache[key] = build_music(*key)
        music_channel.play(music_cache[key], loops=-1)

def rect(c, r):
    pg.draw.rect(s, c, r)

def txt(t, x, y):
    s.blit(font.render(str(t), False, (255, 255, 255)), (x, y))

# HUD: user-supplied pixel reference, converted to paintable color masks.
HUD_PALETTE={'K': (0, 0, 0), 'W': (248, 248, 248), 'B': (88, 168, 240), 'R': (216, 56, 24), 'Y': (248, 216, 112), 'G': (88, 248, 88), 'g': (184, 216, 216), 'O': (216, 160, 56), 'w': (216, 232, 232)}
HUD_MASKS={
    'MARIO': ('   KK KKK     KKK   KKKKK   KK    KKKKK ', '  KRRKRRRK   KRRK  KRRRRKK KRRK  KRRRRKK', ' KRRRRRRRRK KRRRRK KRRKKRK KRRKKKRRKKRRK', ' KRRKRRKRRK KRKKRK KRRKKRK KRRKKKRK KRRK', 'KRRKKRRKRRKKRRKKRRKRRRRRK KRRK KRRK KRRK', 'KRRKKRRKRRKRRRRRRRKRRKKRRKKRRK KRRKKRRK ', 'KRRK KKKRRKRRKKKRRKRRKKRRKKRRK KKRRRRRK ', ' KK     KK KK   KK KK  KK  KK   KKKKKK  '),
    'TIME': ('KKKKKKKKKKKKK   KKKKKKKK', 'KYYYYYYKYYKYYK KYYKYYYYK', 'KYYYYYYKYYKYYYKYYYKYYKK ', 'KKKYYKKKYYKYYYYYYYKYYYYK', '  KYYK KYYKYYKYKYYKYYKK ', '  KYYK KYYKYYKKKYYKYYYYK', '  KKKK KKKKKKK KKKKKKKKK', '                        '),
    'LIVES_X': ('        ', ' KK   KK', ' KWK KWK', '  KWKWK ', '   KWK  ', '  KWKWK ', ' KWK KWK', ' KK   KK'),
    'COIN': ('  KKKK  ', ' KYYKYK ', 'KYYKYKYK', 'KYYKYKYK', 'KYYKYKYK', 'KYKKYKYK', ' KYYKYK ', '  KKKK  '),
    'STAR': ('   RR   ', '   RR   ', 'RRRRRRRR', ' RRRRRR ', '  RRRR  ', ' RRRRRR ', ' RR  RR ', 'R      R'),
    'STAR_X': ('        ', ' KK   KK', ' KWK KWK', '  KWKWK ', '   KWK  ', '  KWKWK ', ' KWK KWK', ' KK   KK'),
    'BOX': ('     KKKKKKKKKKKKKKKKKK     ', '   KKBBBBBBBBBBBBBBBBBBKK   ', '  KBBBBBBBBBBBBBBBBBBBBBBK  ', ' KBBBBBBBBBBBBBBBBBBBBBBBBK ', ' KBBBBKKKKKKKKKKKKKKKKBBBBK ', 'KBBBBK                KBBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBK                  KBBBK', 'KBBBBK                KBBBBK', ' KBBBBKKKKKKKKKKKKKKKKBBBBK ', ' KBBBBBBBBBBBBBBBBBBBBBBBBK ', '  KBBBBBBBBBBBBBBBBBBBBBBK  ', '   KKBBBBBBBBBBBBBBBBBBKK   ', '     KKKKKKKKKKKKKKKKKK     '),
    'COIN_X': ('        ', ' KK   KK', ' KWK KWK', '  KWKWK ', '   KWK  ', '  KWKWK ', ' KWK KWK', ' KK   KK'),
    'MICRO_STAR': ('   OO   ', '   OO   ', 'OOOOOOOO', ' OOOOOO ', '  OOOO  ', ' OOOOOO ', ' OO  OO ', 'O      O'),
    'MICRO_M': ('GGGGGGGG', 'GRRGGRRG', 'GRRRGRRG', 'GRRRRRRG', 'GRGRRRRG', 'GRGGRRRG', 'GRGGGRRG', 'GGG GGGG'),
    'MICRO_D': ('ggggggg ', 'gwwwwwgg', 'gwwggwwg', 'gwwggwwg', 'gwwggwwg', 'gwwggwwg', 'gwwwwwgg', 'ggggggg '),
}
HUD_DIGIT_ROWS=(
    ('        ', ' KKKKKK ', 'KKWWWWKK', 'KWWKKWWK', 'KWWKKWWK', 'KWWKKWWK', 'KKWWWWKK', ' KKKKKK '),
    ('        ', ' KKKKK  ', ' KWWWK  ', ' KKWWK  ', '  KWWK  ', '  KWWK  ', '  KWWK  ', '  KKKK  '),
    ('        ', ' KKKKKK ', 'KKWWWWKK', 'KWWKKWWK', 'KKKWWWK ', ' KWWKKKK', 'KWWWWWWK', 'KKKKKKKK'),
    ('        ', 'KKKKKKK ', 'KWWWWWKK', 'KKKKKWWK', '  KWWWK ', 'KKKKKWWK', 'KWWWWWKK', 'KKKKKKK '),
    ('        ', '  KKKKK ', ' KKWWWK ', 'KKWKWWK ', 'KWKKWWKK', 'KWWWWWWK', 'KKKKWWKK', '   KKKK '),
    ('        ', 'KKKKKKK ', 'KWWWWWK ', 'KWWKKKK ', 'KWWWWWKK', ' KKKKWWK', 'KWWWWWKK', 'KKKKKKK '),
    ('        ', ' KKKKKK ', 'KKWWWWK ', 'KWWKKKK ', 'KWWWWWKK', 'KWWKKWWK', 'KKWWWWKK', ' KKKKKK '),
    ('        ', 'KKKKKKKK', 'KWWWWWWK', 'KWWKKWWK', 'KKKKWWK ', '  KWWK  ', '  KWWK  ', '  KKKK  '),
    ('        ', ' KKKKKK ', 'KKWWWWKK', 'KWWKKWWK', ' KKWWKK ', 'KWWKKWWK', 'KKWWWWKK', ' KKKKKK '),
    ('        ', ' KKKKKK ', 'KKWWWWKK', 'KWWKKWWK', 'KKWWWWWK', ' KKKKWWK', 'KWWWWWKK', 'KKKKKKK '),
)
HUD_DIGITS=tuple(sprite(r,HUD_PALETTE) for r in HUD_DIGIT_ROWS)
HUD_BIG_DIGITS=tuple(pg.transform.scale(im,(8,14)) for im in HUD_DIGITS)
HUD_ART={k:sprite(v,HUD_PALETTE) for k,v in HUD_MASKS.items()}
# LUIGI lettering: match the reference's outlined chip font in green.
HUD_UPPER={
 'L':('10000','10000','10000','10000','11111'),
 'U':('10001','10001','10001','10001','01110'),
 'I':('11111','00100','00100','00100','11111'),
 'G':('01111','10000','10111','10001','01110'),
}
def hud_luigi():
    out=pg.Surface((40,8),pg.SRCALPHA)
    for i,ch in enumerate('LUIGI'):
        dots=[(i*8+x+1,y+1) for y,row in enumerate(HUD_UPPER[ch]) for x,v in enumerate(row) if v=='1']
        for x,y in dots:
            for dx,dy in ((-1,0),(1,0),(0,-1),(0,1)):
                out.set_at((x+dx,y+dy),(0,0,0,255))
        for x,y in dots:out.set_at((x,y),(72,220,66,255))
    return out
HUD_ART['LUIGI']=hud_luigi()
# Three-by-three indicator digits, painted programmatically.
TINY_DIGITS=(
 ('111','101','111'),('010','010','010'),('110','010','011'),
 ('110','010','110'),('101','111','001'),('011','010','110'),
 ('100','111','111'),('111','001','001'),('111','111','111'),('111','111','001'))
def hud_number(target,value,x,y,width,big=False):
    value=int(max(0,value))
    chars=f'{value:0{width}d}'[-width:]
    bank=HUD_BIG_DIGITS if big else HUD_DIGITS
    for i,ch in enumerate(chars):
        target.blit(bank[int(ch)],(x+i*8,y))
def micro_count(target,value,x):
    txt=f'{max(0,value)%100:02}'
    for n,ch in enumerate(txt):
        for y,row in enumerate(TINY_DIGITS[int(ch)]):
            for dx,bit in enumerate(row):
                if bit=='1':target.set_at((x+dx,48+n*5+y),(0,0,0))
                elif dx==1 and y==1:target.set_at((x+dx,48+n*5+y),(88,248,88))
def draw_beta_hud(target,p):
    target.blit(HUD_ART['LUIGI' if p.luigi else 'MARIO'],(16,24))
    target.blit(HUD_ART['LIVES_X'],(32,32))
    hud_number(target,p.lives,40,32,2)
    # Four reference coin icons, as a decorative badge strip.
    for i in range(4):target.blit(HUD_ART['COIN'],(64+8*i,24))
    target.blit(HUD_ART['STAR'],(80,32))
    target.blit(HUD_ART['STAR_X'],(88,32))
    hud_number(target,p.hud_stars,98,24,2,big=True)
    target.blit(HUD_ART['BOX'],(114,18))
    # Keep the center transparent until a power-up is equipped.
    if p.power:
        x,y=128,32
        if p.power==1:
            pg.draw.ellipse(target,(216,56,24),(x-7,y-7,14,9))
            pg.draw.ellipse(target,(248,248,248),(x-5,y-5,4,4))
            pg.draw.ellipse(target,(248,248,248),(x+2,y-5,4,4))
            pg.draw.rect(target,(248,216,112),(x-4,y+1,8,6))
            pg.draw.rect(target,(0,0,0),(x-2,y+2,1,2));pg.draw.rect(target,(0,0,0),(x+1,y+2,1,2))
        else:
            pg.draw.circle(target,(216,56,24),(x,y-3),6)
            pg.draw.circle(target,(248,216,112),(x,y-3),3)
            pg.draw.rect(target,(44,149,60),(x-1,y+3,3,5))
            pg.draw.ellipse(target,(64,194,69),(x-6,y+4,6,3))
    target.blit(HUD_ART['TIME'],(152,24))
    hud_number(target,p.time,152,32,3)
    hud_number(target,p.score,192,24,6)
    target.blit(HUD_ART['COIN'],(208,32))
    target.blit(HUD_ART['COIN_X'],(216,32))
    hud_number(target,p.coins,224,32,2)
    for x,k,v in ((16,'MICRO_STAR',p.hud_stars),(32,'MICRO_M',p.hud_powerups),(48,'MICRO_D',p.hud_deaths)):
        micro_count(target,v,x+3)
        target.blit(HUD_ART[k],(x,56))

HUD_STYLE='maker'
MAKER_FONT=pg.font.Font(None,15)
def maker_panel(target,x,y,w,h):
    panel=pg.Surface((w,h),pg.SRCALPHA)
    pg.draw.rect(panel,(15,22,38,200),(0,0,w,h),border_radius=5)
    pg.draw.rect(panel,(255,220,98,225),(0,0,w,h),1,border_radius=5)
    target.blit(panel,(x,y))
def maker_text(target,value,x,y,color=(255,255,243)):
    target.blit(MAKER_FONT.render(str(value),True,color),(x,y))
def draw_maker_hud(target,p):
    # Compact unobtrusive maker-style counters and clock with no asset files.
    maker_panel(target,4,4,69,18)
    head=luigi if p.luigi else mario
    target.blit(pg.transform.scale(head,(14,14)),(6,6))
    maker_text(target,'x'+str(max(0,p.lives)),21,7)
    target.blit(HUD_ART['COIN'],(37,9))
    maker_text(target,f'x{p.coins:02d}',46,7,(255,232,110))
    maker_panel(target,79,4,98,18)
    maker_text(target,f'{p.world}-{p.stage}',84,7,(255,225,100))
    maker_text(target,f'{p.score:06d}'[-6:],112,7)
    maker_panel(target,183,4,69,18)
    pg.draw.circle(target,(250,237,177),(194,13),6,2)
    pg.draw.line(target,(250,237,177),(194,13),(194,9),1)
    pg.draw.line(target,(250,237,177),(194,13),(198,13),1)
    maker_text(target,f'{max(0,p.time):03d}',206,7,(255,237,112) if p.time>=100 else (255,112,91))
    if p.power or p.star:
        maker_panel(target,4,25,58,16)
        if p.star:
            target.blit(HUD_ART['STAR'],(8,28));maker_text(target,str(math.ceil(p.star/60)),19,27)
        if p.power:maker_text(target,'FIRE' if p.power==2 else 'SUPER',29 if p.star else 9,27)
def draw_game_hud(target,p):
    if HUD_STYLE=='beta':draw_beta_hud(target,p)
    else:draw_maker_hud(target,p)

class Game:
    def __init__(self):
        self.score = 0
        self.coins = 0
        self.lives = 3
        self.hud_stars = self.hud_powerups = self.hud_deaths = 0
        self.world = 1
        self.stage = 1
        self.coop = False
        self.luigi = False
        self.partner = None
        self.reset()

    def reset(self):
        self.tiles = {}
        self.enemies = []
        self.items = []
        self.shots = []
        self.hazards = []
        self.x, self.y = 40.0, 192.0
        self.vx = self.vy = 0.0
        self.power = 0
        self.face = 1
        self.ground = False
        self.jump_chain = 0
        self.last_land = -100
        self.cam = 0.0
        self.time = START_TIME
        self.frame = 0
        self.inv = 0
        self.star = 0
        self.delay = 0
        self.state = 'play'
        self.goal = 198 * T
        self.level_w = LEVEL_W
        self.boss_hp = 5
        self.active_cams = [0.0]
        self.world_tick = True

        if self.stage == 4:
            self.theme = 'castle'
        elif (self.world, self.stage) in ((2, 2), (7, 2)):
            self.theme = 'water'
        elif (self.world, self.stage) in ((1, 2), (4, 2)):
            self.theme = 'underground'
        elif self.stage == 3:
            self.theme = 'sky'
        else:
            self.theme = 'overworld'

        if (self.world, self.stage) == (1, 1):
            for x in range(LEVEL_W):
                if x not in list(range(69, 71)) + list(range(86, 89)) + list(range(153, 155)):
                    for y in (13, 14):
                        self.tiles[x, y] = 'ground'
            for x, y, k in [(16, 9, '?'), (20, 9, 'brick'), (21, 9, 'M'), (22, 9, 'brick'),
                            (23, 9, '?'), (24, 9, 'brick'), (22, 5, '?'), (78, 9, 'M'),
                            (79, 9, 'brick'), (80, 9, '?'), (94, 5, 'brick'), (95, 5, 'brick'),
                            (96, 5, 'brick'), (106, 9, '?'), (109, 9, 'M'), (112, 9, '?'),
                            (129, 9, 'brick'), (130, 9, '?'), (131, 9, 'brick'),
                            (168, 9, 'brick'), (169, 9, '?')]:
                self.tiles[x, 10 if y == 9 or x >= 94 else 7] = k
            for x, h in [(28, 1), (38, 1), (46, 1), (57, 1), (163, 1), (179, 1)]:
                for a in range(2):
                    for y in range(13 - h, 13):
                        self.tiles[x + a, y] = 'pipeL' if a == 0 else 'pipeR'
            for start, n in [(134, 4), (140, 4), (148, 4), (181, 8)]:
                for i in range(n):
                    for j in range(i + 1):
                        self.tiles[start + i, 12 - j] = 'step'
            for x in (22, 40, 51, 52, 80, 97, 98, 114, 115, 124, 125, 128, 171, 172, 174):
                self.enemies.append([x * 16.0, 208.0, -ENEMY_SPEED, 0.0, True, 'goomba'])
        else:
            rng = random.Random(self.world * 100 + self.stage)
            for x in range(LEVEL_W):
                if self.theme in ('castle', 'water') or x < 12 or x > 185 or x % 31 not in (0, 1, 2):
                    for y in (13, 14):
                        self.tiles[x, y] = 'ground'
            for x in range(16, 185, 9):
                y = rng.choice((9, 10, 10, 10))
                self.tiles[x, y] = rng.choice(('?', 'M', 'brick', 'star', 'life'))
                for j in range(1, rng.randint(2, 5)):
                    self.tiles[x + j, y] = 'brick'
                if self.theme != 'water':
                    kind = 'koopa' if x % 2 else 'goomba'
                    self.enemies.append([x * 16 + 64.0, 208.0, -ENEMY_SPEED, 0.0, True, kind])
                else:
                    self.enemies.append([x * 16.0, float(y * 16), -0.8, 0.0, True, 'fish'])
            if self.theme == 'castle':
                for x in range(25, 180, 24):
                    self.hazards.append((x * 16, 195))
                self.enemies.append([190 * 16.0, 208.0, -0.4, 0.0, True, 'bowser'])
            elif self.theme != 'water':
                for x in range(35, 180, 35):
                    for a in range(2):
                        self.tiles[x + a, 12] = 'pipeL' if a == 0 else 'pipeR'

    def restart(self):
        self.score = 0
        self.coins = 0
        self.lives = 3
        self.hud_stars = self.hud_powerups = self.hud_deaths = 0
        self.world = 1
        self.stage = 1
        self.reset()

    def advance(self):
        if self.stage == 4:
            if self.world == 8:
                self.restart()
                return
            self.world += 1
            self.stage = 1
        else:
            self.stage += 1
        power = self.power
        self.lives = max(1, self.lives)
        self.reset()
        self.power = power
        if power:
            self.y -= 15

    def respawn(self):
        p = self.partner if self.coop else None
        if p and p.state not in ('play', 'win'):
            p = None
        self.state = 'play'
        if self.time <= 1:
            self.time = START_TIME
        self.x = (p.x - 24) if p else 40.0
        self.y = (p.y - 40) if p else 192.0
        self.vx = self.vy = 0.0
        self.power = 0
        self.inv = INV_FRAMES
        self.ground = False
        if p:
            self.cam = p.cam
            # Never drop in over a pit or inside a block.
            while self.x > 40.0:
                b = self.box()
                cols = (b.left // T, (b.right - 1) // T)
                if (all((c, 13) in self.tiles for c in cols)
                        and not any(b.colliderect(q) for _, _, q in self.solids(b))):
                    break
                self.x -= 4
            else:
                self.x, self.y = 40.0, 192.0

    def box(self):
        return pg.Rect(round(self.x), round(self.y), 12, 30 if self.power else 15)

    def solids(self, r):
        return [(x, y, pg.Rect(x * T, y * T, T, T))
                for x in range(r.left // T, r.right // T + 1)
                for y in range(r.top // T, r.bottom // T + 1) if (x, y) in self.tiles]

    def coin(self):
        self.coins += 1
        self.score += 200
        sound('coin')
        if self.coins >= 100:
            self.coins -= 100
            self.lives += 1

    def bump(self, x, y):
        k = self.tiles.get((x, y))
        if k == '?':
            self.coin()
            self.tiles[x, y] = 'used'
        elif k == 'M':
            self.items.append([x * 16.0, y * 16.0 - 16, 1.0, 0.0,
                               'flower' if self.power else 'mushroom'])
            self.tiles[x, y] = 'used'
        elif k in ('star', 'life'):
            self.items.append([x * 16.0, y * 16.0 - 16, 1.0, 0.0, k])
            self.tiles[x, y] = 'used'
        elif k == 'brick' and self.power:
            del self.tiles[x, y]
            self.score += 50

    def die(self):
        self.hud_deaths += 1
        self.lives -= 1
        sound('die')
        self.state = 'dead'
        self.delay = 90
        self.vx = self.vy = 0.0

    def update(self, keys, jump, fire):
        if self.state != 'play':
            if self.state == 'dead':
                self.delay -= 1
                if self.delay <= 0:
                    if self.coop:
                        if self.lives <= 0:
                            self.state = 'out'
                        else:
                            self.respawn()
                    elif self.lives <= 0:
                        self.restart()
                    else:
                        self.reset()
            return

        self.frame += 1
        self.star = max(0, self.star - 1)
        self.inv = max(0, self.inv - 1)
        if self.frame % TIME_TICK == 0:
            self.time -= 1
        if self.time <= 0:
            self.die()
            return

        d = int(keys[pg.K_RIGHT]) - int(keys[pg.K_LEFT])
        run = keys[pg.K_x] or keys[pg.K_LSHIFT]
        limit = RUN_MAX if run else WALK_MAX
        if d:
            self.face = d
            if self.vx * d < 0:
                self.vx += d * SKID_DECEL
            else:
                self.vx += d * (RUN_ACCEL if run else WALK_ACCEL)
            self.vx = max(-limit, min(limit, self.vx))
        else:
            self.vx *= 0.86 if self.ground else 0.98
            if abs(self.vx) < 0.05:
                self.vx = 0.0

        if jump:
            if self.ground:
                self.jump_chain = (self.jump_chain % 3 + 1) if self.frame - self.last_land < 20 and abs(self.vx) > 1.2 else 1
                self.vy = JUMP_V - (self.jump_chain - 1) * 0.65
                self.ground = False
                sound('jump')
            elif self.theme == 'water':
                self.vy = SWIM_V
                sound('jump')
        if not (keys[pg.K_z] or keys[pg.K_SPACE] or keys[pg.K_UP]) and self.vy < JUMP_CUT:
            self.vy = JUMP_CUT
        if self.theme == 'water' and self.vy < SWIM_V - 0.4:
            self.vy = SWIM_V - 0.4

        if fire and self.power == 2 and len(self.shots) < 2:
            self.shots.append([self.x + (12 if self.face > 0 else -5), self.y + 12, self.face * 4.0, 0.0])
            sound('fire')

        if not self.ground and keys[pg.K_DOWN] and self.theme != "water":
            self.vy = MAX_FALL
        was_ground = self.ground
        self.x += self.vx
        r = self.box()
        for x, y, b in self.solids(r):
            if r.colliderect(b):
                if self.vx > 0:
                    self.x = b.left - r.width
                elif self.vx < 0:
                    self.x = b.right
                self.vx = 0.0
                r = self.box()

        self.x = max(0 if self.coop else self.cam, self.x)
        self.x = min(self.level_w * T - 12, self.x)
        self.vy = min(MAX_FALL, self.vy + (GRAVITY_WATER if self.theme == 'water' else GRAVITY))
        self.y += self.vy
        r = self.box()
        self.ground = False
        for x, y, b in self.solids(r):
            if r.colliderect(b):
                if self.vy > 0:
                    self.y = b.top - r.height
                    self.ground = True
                elif self.vy < 0:
                    self.y = b.bottom
                    self.bump(x, y)
                self.vy = 0.0
                r = self.box()
        if not self.ground and self.vy >= 0:
            # Sub-pixel gravity rounds away for a frame; feet are still touching.
            feet = r.move(0, 1)
            if any(feet.colliderect(b) for _, _, b in self.solids(feet)):
                self.y = float(r.y)
                self.vy = 0.0
                self.ground = True
        if self.ground and not was_ground:
            self.last_land = self.frame
        if self.theme == 'water' and self.y < 0:
            self.y = 0.0
            self.vy = max(0.0, self.vy)
        if self.y > H + 20:
            self.die()
            return

        self.cam = max(0 if self.coop else self.cam,
                       min(self.level_w * T - W, self.x - 110))
        if not self.coop:
            self.active_cams = [self.cam]
        cams = self.active_cams

        for e in self.enemies:
            if not e[4] or not any(c - 32 < e[0] < c + W + 32 for c in cams):
                continue
            if self.world_tick:
                e[0] += e[2]
                er = pg.Rect(e[0], e[1] - 13, 16, 13)
                if any(er.colliderect(b) for _, _, b in self.solids(er)):
                    e[0] -= e[2]
                    e[2] *= -1
                e[3] = 0 if e[5] == 'fish' else min(6, e[3] + 0.25)
                e[1] += e[3]
                er = pg.Rect(e[0], e[1] - 13, 16, 13)
                for _, _, b in self.solids(er):
                    if er.colliderect(b) and e[3] > 0:
                        e[1] = b.top
                        e[3] = 0
                if e[1] > H + 24:
                    e[4] = False
            else:
                er = pg.Rect(e[0], e[1] - 13, 16, 13)

            if e[5] == 'shell' and e[2] != 0:
                for o in self.enemies:
                    if o is e or not o[4] or o[5] == 'bowser':
                        continue
                    if er.colliderect(pg.Rect(o[0], o[1] - 13, 16, 13)):
                        o[4] = False
                        self.score += 100
                        sound('stomp')

            if not e[4]:
                continue
            if self.box().colliderect(er):
                if self.star:
                    e[4] = False
                    self.score += 100
                    sound('stomp')
                elif e[5] == 'koopa' and self.vy > 0 and self.box().bottom < er.top + 10:
                    e[5] = 'shell'
                    e[2] = 0.0
                    self.y = float(er.top - self.box().height)
                    self.vy = STOMP_BOUNCE
                    self.score += 100
                    sound('stomp')
                elif e[5] == 'shell' and e[2] == 0:
                    if self.vy > 0 and self.box().bottom < er.top + 10:
                        self.y = float(er.top - self.box().height)
                        self.vy = STOMP_BOUNCE
                    else:
                        e[2] = SHELL_SPEED if er.centerx >= self.box().centerx else -SHELL_SPEED
                    sound('stomp')
                elif e[5] == 'shell' and e[2] != 0 and self.vy > 0 and self.box().bottom < er.top + 10:
                    # A stomp stops a sliding shell; keep it alive for later kicks.
                    e[2] = 0.0
                    self.y = float(er.top - self.box().height)
                    self.vy = STOMP_BOUNCE
                    self.score += 100
                    sound('stomp')
                elif e[5] != 'bowser' and self.vy > 0 and self.box().bottom < er.top + 10:
                    e[4] = False
                    self.vy = STOMP_BOUNCE
                    self.score += 100
                    sound('stomp')
                elif e[5] == 'shell' and (er.centerx - self.box().centerx) * e[2] >= 0:
                    pass  # sliding away from the player who kicked it
                elif not self.inv:
                    if self.power:
                        self.power = 0
                        self.y += 15
                        self.inv = INV_FRAMES
                    else:
                        self.die()
                        return

        for i in self.items[:]:
            if i[4] in ('mushroom', 'star') and self.world_tick:
                i[0] += i[2]
                ir = pg.Rect(i[0], i[1], 16, 16)
                if any(ir.colliderect(b) for _, _, b in self.solids(ir)):
                    i[0] -= i[2]
                    i[2] *= -1
                i[3] = min(6, i[3] + 0.25)
                i[1] += i[3]
                ir = pg.Rect(i[0], i[1], 16, 16)
                for _, _, b in self.solids(ir):
                    if ir.colliderect(b) and i[3] > 0:
                        i[1] = b.top - 16
                        i[3] = -3.0 if i[4] == 'star' else 0.0
            if self.box().colliderect(pg.Rect(i[0], i[1], 16, 16)):
                if i[4] == 'star':
                    self.hud_stars += 1
                    self.star = 600
                elif i[4] == 'life':
                    self.lives += 1
                else:
                    self.hud_powerups += 1
                    if not self.power:
                        self.y -= 15
                    self.power = 2 if i[4] == 'flower' else max(1, self.power)
                    self.score += 1000
                self.items.remove(i)
                sound('grow')
                continue
            if i[1] > H + 24:
                self.items.remove(i)

        for b in self.shots[:]:
            b[0] += b[2]
            br = pg.Rect(b[0], b[1], 5, 5)
            if any(br.colliderect(q) for _, _, q in self.solids(br)):
                self.shots.remove(b)
                continue
            b[3] += 0.25
            b[1] += b[3]
            br = pg.Rect(b[0], b[1], 5, 5)
            if any(br.colliderect(q) for _, _, q in self.solids(br)):
                b[1] -= b[3]
                b[3] = -3.0
            hit = False
            for e in self.enemies:
                if e[4] and br.colliderect(pg.Rect(e[0], e[1] - 13, 16, 13)):
                    if e[5] == 'bowser':
                        self.boss_hp -= 1
                        e[4] = self.boss_hp > 0
                    else:
                        e[4] = False
                    self.score += 100
                    hit = True
                    break
            if hit or not any(c - 16 < b[0] < c + W + 16 for c in cams) or b[1] > H:
                self.shots.remove(b)

        for hx, hy in self.hazards:
            for j in range(1, 5):
                ang = self.frame * 0.035
                px = hx + math.cos(ang) * j * 8
                py = hy + math.sin(ang) * j * 8
                if not self.star and not self.inv and self.box().colliderect(pg.Rect(px - 4, py - 4, 8, 8)):
                    if self.power:
                        self.power = 0
                        self.y += 15
                        self.inv = INV_FRAMES
                    else:
                        self.die()
                        return

        if self.x >= self.goal:
            self.state = 'win'
            self.score += self.time * 50
            sound('win')

    def draw(self, camera=None):
        s.blit(BACKDROPS[self.theme],(0,0))
        c=int(self.cam) if camera is None else camera.pixel_origin()
        if self.theme in ('overworld','sky'):
            for x in range(-160,W+160,136):
                a=x-(c//4)%136
                h=100 if self.theme=='overworld' else 124
                pts=[(a+i,208-int(h*max(0,math.sin(math.pi*i/136))**.86)) for i in range(137)]
                poly=pts+[(a+136,240),(a,240)]
                pg.draw.polygon(s,(69,145,195),poly)
                pg.draw.lines(s,(170,220,230),False,pts,3)
                inner=[(a+i,211-int((h-11)*max(0,math.sin(math.pi*i/136))**.86)) for i in range(137)]
                pg.draw.polygon(s,(118,185,207),inner+[(a+136,240),(a,240)])
            if self.theme=='overworld':
                for x in range(-90,W+90,105):
                    a=x-(c//2)%105
                    pts=[(a+i,209-int(53*max(0,math.sin(math.pi*i/105))**.65)) for i in range(106)]
                    pg.draw.polygon(s,(29,111,57),pts+[(a+105,240),(a,240)])
                    inner=[(a+i,210-int(47*max(0,math.sin(math.pi*i/105))**.65)) for i in range(106)]
                    pg.draw.polygon(s,(85,175,51),inner+[(a+105,240),(a,240)])
                    for j in range(9):
                        bx=a+12+j*9; by=202-int(36*max(0,math.sin(math.pi*(bx-a)/105)))
                        rect((125,205,68),(bx,by,3,2))
            for x in range(-80,W+100,112):
                a=x-(c//6)%112
                for dx,dy,r in ((0,0,8),(10,-5,11),(24,-8,12),(36,0,9)):
                    pg.draw.circle(s,(112,176,217),(a+dx,86+dy+3),r)
                    pg.draw.circle(s,(255,252,235),(a+dx,86+dy),r)
                rect((246,248,226),(a+1,87,34,6))
        elif self.theme=='water':
            for x in range(-32,W+32,32):
                a=x-(c//3)%32
                pg.draw.circle(s,(119,210,224),(a,55+(x*7)%130),3,1)
        for x in range(max(0,c//T),min(self.level_w,(c+W)//T+2)):
            for y in range(15):
                k=self.tiles.get((x,y))
                if k is not None:s.blit(tile_art(k,self.theme),(x*T-c,y*T))

        for e in self.enemies:
            if not e[4]:
                continue
            a = int(e[0]) - c
            b = int(e[1]) - 13
            if e[5] == 'goomba':
                draw_beta_goomba(s,a,b,self.frame,e[2])
            elif e[5] in ('koopa','shell'):
                s.blit(pg.transform.flip(koopa if e[5]=='koopa' else shell,e[2]>0,False),(a,b))
            elif e[5] == 'fish':
                pg.draw.ellipse(s, (220, 45, 20), (a, b, 15, 12))
                rect((255, 255, 255), (a + 2, b + 2, 4, 4))
            else:
                pg.draw.ellipse(s, (0, 150, 0), (a - 8, b - 12, 30, 25))
                rect((240, 170, 50), (a - 10, b - 7, 13, 12))

        for hx, hy in self.hazards:
            for j in range(1, 5):
                ang = self.frame * 0.035
                px = hx + math.cos(ang) * j * 8
                py = hy + math.sin(ang) * j * 8
                pg.draw.circle(s, (255, 100, 0), (int(px) - c, int(py)), 4)

        for x, y, _, __, k in self.items:
            a = int(x) - c
            b = int(y)
            if k == 'mushroom':
                pg.draw.ellipse(s, (220, 40, 0), (a, b, 16, 11))
                rect((255, 220, 160), (a + 4, b + 8, 8, 8))
                pg.draw.circle(s, (255, 255, 220), (a + 5, b + 4), 2)
            elif k == 'flower':
                pg.draw.circle(s, (255, 120, 0), (a + 8, b + 6), 6)
                pg.draw.circle(s, (255, 240, 120), (a + 8, b + 6), 2)
                rect((0, 160, 0), (a + 7, b + 10, 2, 6))
            elif k == 'star':
                pg.draw.circle(s, (255, 230, 60), (a + 8, b + 8), 7)
                pg.draw.circle(s, (255, 255, 200), (a + 8, b + 8), 3)
            else:
                rect((255, 245, 210), (a + 2, b + 2, 12, 12))
                txt('U', a + 6, b + 4)

        for x, y, _, __ in self.shots:
            pg.draw.circle(s, (255, 100, 0), (int(x) - c, int(y)), 3)

        a = self.goal - c
        rect((230, 255, 220), (a + 6, 48, 2, 160))
        pg.draw.circle(s, (0, 168, 0), (a + 7, 47), 4)
        pg.draw.polygon(s, (255, 255, 255), [(a + 6, 54), (a - 15, 54), (a + 6, 68)])
        a += 50
        rect((175, 68, 12), (a, 160, 48, 48))
        rect((175, 68, 12), (a + 12, 144, 24, 16))
        rect((0, 0, 0), (a + 18, 184, 12, 24))

        if not self.inv or self.inv // 4 % 2 == 0:
            s.blit(player_art(self),(int(self.x)-c-2,int(self.y)))
        if self.partner and self.partner.state not in ('dead','out'):
            s.blit(player_art(self.partner),(int(self.partner.x)-c-2,int(self.partner.y)))

        draw_game_hud(s,self)
        if self.state == 'win':
            txt('GAME CLEAR!  ENTER TO RESTART' if (self.world, self.stage) == (8, 4)
                else 'COURSE CLEAR!  ENTER TO CONTINUE', 30, 105)
        elif self.state == 'dead':
            txt(f'LIVES x {self.lives}', 100, 105)
        elif self.state == 'out':
            txt('OUT - PARTNER CAN CONTINUE', 35, 105)

menu_index = 0
menu_options = ("START GAME", "MARIO & LUIGI", "YOU VS. BOO", "LEVEL EDITOR", "WORLD SELECT", "HOW TO PLAY", "EXIT")
menu_page = "home"
selected_world = 1
selected_stage = 1

def draw_menu():
    s.fill((20, 48, 104))
    def center(label, y, size=16, color=(255, 245, 210)):
        im = pg.font.Font(None, size).render(label, False, color)
        s.blit(im, ((W - im.get_width()) // 2, y))
    rect((250, 208, 80), (9, 9, 238, 222))
    rect((22, 61, 125), (12, 12, 232, 216))
    rect((125, 32, 26), (19, 19, 218, 65))
    rect((245, 185, 66), (19, 19, 218, 3))
    center("Boring! 1.x", 25, 33)
    center("Engine", 51, 27)
    center(f"by {STUDIO}", 88, 14, (255, 218, 100))
    if menu_page == "home":
        for i, label in enumerate(menu_options):
            y = 100 + i * 15
            rect((255, 205, 65) if i == menu_index else (10, 30, 72), (25, y, 206, 15))
            rect((160, 45, 25) if i == menu_index else (42, 92, 155), (27, y + 1, 202, 13))
            center(label, y + 2, 15)
            if i == menu_index:
                s.blit(pg.transform.scale(mario,(13,13)), (31, y+1))
    elif menu_page == "world":
        center("WORLD SELECT", 112, 22)
        center(f"< WORLD {selected_world}-{selected_stage} >", 145, 22)
        center("LEFT / RIGHT: WORLD", 175, 13)
        center("UP / DOWN: STAGE", 190, 13)
    else:
        center("HOW TO PLAY", 111, 22)
        center("ARROWS: MOVE", 140)
        center("Z / SPACE: JUMP", 157)
        center("X: RUN / FIRE", 174)
        center("ESC: HOME / M: MUSIC", 191, 13)
    center(NINTENDO_CREDIT, 207, 12)
    center(CREDIT, 217, 12)

class MappedKeys:
    MAP = {pg.K_RIGHT: pg.K_d, pg.K_LEFT: pg.K_a, pg.K_x: pg.K_g,
           pg.K_z: pg.K_f, pg.K_SPACE: pg.K_w, pg.K_UP: pg.K_w,
           pg.K_LSHIFT: pg.K_LSHIFT, pg.K_DOWN: pg.K_s}
    def __init__(self, keys):
        self.keys = keys
    def __getitem__(self, k):
        if k in self.MAP:
            return self.keys[self.MAP[k]]
        return False

def link_players(a, b):
    a.coop = b.coop = True
    a.luigi = False
    b.luigi = True
    a.partner = b
    b.partner = a
    b.x = a.x + 18
    b.cam = a.cam

def coop_step(a, b, keys, jump, fire, j2, f2):
    # Re-link every frame: reset() rebinds these containers.
    for name in ('tiles', 'enemies', 'items', 'hazards'):
        setattr(b, name, getattr(a, name))
    a.active_cams = b.active_cams = [a.cam, b.cam]
    a.world_tick = a.state == 'play'
    b.world_tick = not a.world_tick
    a.update(keys, jump, fire)
    b.boss_hp = a.boss_hp
    b.update(MappedKeys(keys), j2, f2)
    a.boss_hp = b.boss_hp
    if a.state == 'play' and b.state == 'play':
        b.time = a.time
    elif b.state == 'play':
        a.time = b.time

def race_setup(level):
    a = Game()
    a.tiles.clear()
    a.enemies.clear()
    a.goal = 110 * 16
    a.level_w = 124
    for x in range(124):
        if x not in (32, 33, 65, 66, 92, 93):
            for y in (13, 14):
                a.tiles[x, y] = 'ground'
    for x in range(16, 108, 11):
        for j in range(1 + level % 2):
            a.tiles[x, 12 - j] = 'step'
    return a

# ===== Thunder-inspired 2D framework =====
class Component:
    def __init__(self):
        self.actor=None
        self.enabled=True
    def start(self):pass
    def fixed_update(self):pass

class Transform(Component):
    def __init__(self,x=0.,y=0.):
        super().__init__()
        self.x,self.y=float(x),float(y)
        self.rotation=0.
        self.sx=self.sy=1.
    def point(self,x,y):
        c=math.cos(self.rotation);sn=math.sin(self.rotation)
        return self.x+x*self.sx*c-y*self.sy*sn,self.y+x*self.sx*sn+y*self.sy*c

class Actor:
    def __init__(self,name):
        self.name=name
        self.enabled=True
        self.components=[]
        self.transform=self.add_component(Transform())
    def add_component(self,component):
        if component.actor is not None:raise ValueError('Component already attached')
        component.actor=self
        self.components.append(component)
        component.start()
        return component
    def component(self,kind):
        return next((c for c in self.components if isinstance(c,kind)),None)
    def fixed_update(self):
        if self.enabled:
            for c in self.components:
                if c.enabled:c.fixed_update()

class Camera(Component):
    """Native pixel-space orthographic camera."""
    def __init__(self,width=W,height=H):
        super().__init__()
        self.width,self.height=width,height
    def pixel_origin(self):return math.floor(self.actor.transform.x)
    def world_to_screen(self,x,y):
        return x-self.actor.transform.x,y-self.actor.transform.y
    @staticmethod
    def viewport(window_w,window_h,source_w,source_h):
        scale=min(window_w/source_w,window_h/source_h)
        w=max(1,math.floor(source_w*scale));h=max(1,math.floor(source_h*scale))
        return ((window_w-w)//2,(window_h-h)//2,w,h)

class NativeBehaviour(Component):
    """Binds an existing Boring Engine world to a scene actor."""
    def __init__(self,game):
        super().__init__();self.game=game
    def fixed_update(self):
        self.actor.transform.x=self.game.x
        self.actor.transform.y=self.game.y
        self.actor.enabled=self.game.state!='out'

class SpriteRender(Component):
    def __init__(self,game,camera):
        super().__init__();self.game=game;self.camera=camera
    def draw(self,target):
        global s
        saved=s;s=target
        try:
            self.camera.actor.transform.x=self.game.cam
            self.game.draw(self.camera)
        finally:s=saved

class Scene:
    def __init__(self,name):
        self.name=name;self.actors=[]
    def compose_actor(self,name,*components):
        actor=Actor(name)
        for c in components:actor.add_component(c)
        self.actors.append(actor)
        return actor
    def fixed_update(self):
        for actor in self.actors:actor.fixed_update()

class TitleScene(Scene):
    def __init__(self):
        super().__init__('Title')
    def draw(self,target):
        global s
        old=s;s=target
        try:draw_menu()
        finally:s=old
    def soundtrack(self):return 'menu',False

class PlayScene(Scene):
    def __init__(self,mode='solo',world=1,stage=1,race_level=0):
        super().__init__('Course')
        self.mode=mode
        self.race_level=race_level
        self.boo=40.
        self.race_frames=0
        self.result=''
        self.g=None;self.g2=None
        self.reset(world,stage)
    def bind_actors(self):
        self.actors.clear();self.renderers=[]
        games=[self.g] if self.g2 is None else [self.g,self.g2]
        for i,game in enumerate(games):
            camera=self.compose_actor('Camera%d'%i,Camera()).component(Camera)
            actor=self.compose_actor('Mario' if i==0 else 'Luigi',NativeBehaviour(game),SpriteRender(game,camera))
            self.renderers.append(actor.component(SpriteRender))
        if self.mode=='boo':
            self.ghost=self.compose_actor('Boo')
            self.ghost.transform.x=self.boo;self.ghost.transform.y=155
    def reset(self,world=1,stage=1):
        self.g=race_setup(self.race_level) if self.mode=='boo' else Game()
        if self.mode!='boo':
            self.g.world=world;self.g.stage=stage;self.g.reset()
        self.g2=Game() if self.mode=='multi' else None
        if self.g2 is not None:
            self.g2.world=world;self.g2.stage=stage;self.g2.reset()
            link_players(self.g,self.g2)
        self.boo=40.;self.race_frames=0;self.result=''
        self.bind_actors()
    def step(self,keys,actions):
        jump,fire,j2,f2=actions
        if self.mode=='multi':
            coop_step(self.g,self.g2,keys,jump,fire,j2,f2)
        elif self.mode=='boo':
            if not self.result:
                self.g.update(keys,jump,fire)
                self.race_frames+=1
                self.boo+=1.65+self.race_level*.22
                self.ghost.transform.x=self.boo
                self.ghost.transform.y=155+8*math.sin(self.race_frames*.07)
                if self.g.state=='win':
                    self.result='MARIO WINS!'
                elif self.g.state in ('dead','out') or self.boo>=self.g.goal:
                    self.result='BOO WINS!'
        else:
            self.g.update(keys,jump,fire)
        self.fixed_update()
    def advance(self):
        if self.mode=='boo' and self.result:
            if self.result=='MARIO WINS!':self.race_level=min(3,self.race_level+1)
            self.reset()
        elif self.mode=='multi':
            if self.g.state in ('win','out') and self.g2.state in ('win','out'):
                if self.g.state==self.g2.state=='out':self.reset()
                else:
                    self.g.advance();self.g2.advance()
                    link_players(self.g,self.g2)
        elif self.g.state=='win':self.g.advance()
    def soundtrack(self):
        mg=self.g2 if self.mode=='multi' and self.g.state!='play' else self.g
        if mg.state=='play':return ('star' if mg.star else mg.theme),mg.time<100
        return None,False
    def draw_ghost(self,target):
        global s
        old=s;s=target
        try:
            bx=int(self.ghost.transform.x-self.g.cam)
            by=int(self.ghost.transform.y)
            pg.draw.circle(s,(245,245,255),(bx,by),9)
            pg.draw.polygon(s,(245,245,255),[(bx-6,by+4),(bx-12,by+9),(bx+3,by+7)])
            pg.draw.circle(s,(30,20,40),(bx+3,by-3),2)
            pg.draw.circle(s,(30,20,40),(bx+6,by-3),1)
            txt(f'BOO {self.race_level+1}  {self.race_frames/FPS:.1f}s',65,66)
            if self.result:
                rect((0,0,0),(30,88,196,44))
                txt(self.result,92,96)
                txt('ENTER: NEXT RACE / RETRY',55,113)
        finally:s=old


# ===== Boring! 1.x Engine: Course Editor =====
BUILDER_TITLE=f"{TITLE} - Level Editor"
EDITOR_W,EDITOR_H=640,360
EDITOR_TOP=72
EDITOR_COLS=EDITOR_W//T
COURSE_WIDTH=212
BUILDER_THEMES=('overworld','underground','water','sky','castle')
BUILDER_TOOLS=(
 ('ground','Ground'),('brick','Brick'),('?','Coin block'),('M','Mushroom'),
 ('star','Star'),('life','1-UP'),('step','Step'),('pipe','Pipe'),
 ('goomba','Goomba'),('koopa','Koopa'),('fish','Fish'),('bowser','Bowser'),
 ('spawn','Start'),('goal','Goal'),('erase','Erase'))
ENEMY_TOOLS=('goomba','koopa','fish','bowser')
class CourseBlueprint:
    """Immutable snapshots of a RAM-only editor course."""
    def __init__(self,template=False):
        self.width=COURSE_WIDTH;self.theme='overworld'
        self.tiles={(x,y):'ground' for x in range(self.width) for y in (13,14)}
        self.enemies={};self.spawn=(2,12);self.goal=28
        if template:self.copy_campaign()
    def copy_campaign(self):
        g=Game();g.world=selected_world;g.stage=selected_stage;g.reset()
        self.width=g.level_w;self.theme=g.theme;self.tiles=dict(g.tiles)
        self.enemies={(int(e[0]//T),int(e[1]//T)-1):e[5] for e in g.enemies if e[4] and (int(e[0]//T),int(e[1]//T)-1) not in self.tiles and 0<=int(e[1]//T)-1<15}
        self.spawn=(int(g.x//T),12);self.goal=int(g.goal//T)
    def snapshot(self):
        return (self.width,self.theme,dict(self.tiles),dict(self.enemies),self.spawn,self.goal)
    def restore(self,state):
        self.width,self.theme,tiles,enemies,self.spawn,self.goal=state
        self.tiles=dict(tiles);self.enemies=dict(enemies)
    def clone(self):
        q=CourseBlueprint.__new__(CourseBlueprint);q.restore(self.snapshot());return q

KENGINE_VERSION=1
KENGINE_BYTES_LIMIT=1_000_000
COURSE_TILE_TYPES={'ground','brick','?','M','star','life','step','pipeL','pipeR','used'}
def encode_course(course):
    return {'format':'KENGINE','version':KENGINE_VERSION,
        'width':course.width,'theme':course.theme,'spawn':list(course.spawn),'goal':course.goal,
        'tiles':[[x,y,k] for (x,y),k in sorted(course.tiles.items())],
        'enemies':[[x,y,k] for (x,y),k in sorted(course.enemies.items())]}
def decode_course(data):
    if type(data) is not dict or data.get('format')!='KENGINE' or type(data.get('version')) is not int or data['version']!=KENGINE_VERSION:
        raise ValueError('Not a supported KENGINE v1 course.')
    width=data.get('width')
    if type(width) is not int or not 16<=width<=512:raise ValueError('Invalid course width.')
    theme=data.get('theme')
    if theme not in BUILDER_THEMES:raise ValueError('Invalid course theme.')
    def cell(x,y):
        if type(x) is not int or type(y) is not int or not 0<=x<width or not 0<=y<15:
            raise ValueError('Invalid course coordinates.')
        return x,y
    raw=data.get('spawn')
    if type(raw) is not list or len(raw)!=2:raise ValueError('Invalid starting position.')
    spawn=cell(*raw)
    goal=data.get('goal')
    if type(goal) is not int or not 0<=goal<width:raise ValueError('Invalid goal.')
    def parse_list(name,allowed):
        raw=data.get(name)
        if type(raw) is not list or len(raw)>width*15:raise ValueError('Invalid '+name+'.')
        out={}
        for entry in raw:
            if type(entry) is not list or len(entry)!=3:raise ValueError('Invalid '+name+' entry.')
            x,y,k=entry;pt=cell(x,y)
            if type(k) is not str or k not in allowed or pt in out:raise ValueError('Unknown or duplicate '+name+' entry.')
            out[pt]=k
        return out
    tiles=parse_list('tiles',COURSE_TILE_TYPES);enemies=parse_list('enemies',set(ENEMY_TOOLS))
    if spawn in tiles or spawn in enemies or set(tiles)&set(enemies):
        raise ValueError('A tile or enemy overlaps another placed object.')
    q=CourseBlueprint.__new__(CourseBlueprint);q.restore((width,theme,tiles,enemies,spawn,goal))
    return q
def load_kengine(filename):
    p=Path(filename)
    if p.suffix.lower()!='.kengine':raise ValueError('Choose a .kengine course file.')
    # Bounded read; parsing JSON cannot execute Python code.
    with p.open('rb') as f:raw=f.read(KENGINE_BYTES_LIMIT+1)
    if len(raw)>KENGINE_BYTES_LIMIT:raise ValueError('Course exceeds 1 MB.')
    return decode_course(json.loads(raw.decode('utf-8')))
def save_kengine(course,filename,overwrite=False):
    p=Path(filename).expanduser()
    if p.suffix.lower()!='.kengine':p=p.with_name(p.name+'.kengine')
    # Verify both the schema and final data before replacing a user-selected file.
    data=encode_course(course);decode_course(data)
    raw=(json.dumps(data,ensure_ascii=True,separators=(',',':'))+'\n').encode('utf-8')
    if len(raw)>KENGINE_BYTES_LIMIT:raise ValueError('Course exceeds 1 MB.')
    # Write a complete sibling temporary file, then publish atomically.
    if p.exists() and not overwrite:raise FileExistsError('File already exists.')
    temp=None
    try:
        with tempfile.NamedTemporaryFile('wb',dir=str(p.parent),prefix='.'+p.name+'.',suffix='.tmp',delete=False) as f:
            temp=f.name;f.write(raw);f.flush();os.fsync(f.fileno())
        if not overwrite:
            # Hard-link creation is atomic and refuses to replace an existing file.
            os.link(temp,p);os.unlink(temp);temp=None
        else:
            os.replace(temp,p);temp=None
    finally:
        if temp is not None:
            try:os.unlink(temp)
            except OSError:pass
    return p

class BuilderGame(Game):
    def __init__(self,course):
        self.course=course.clone()
        super().__init__()
    def reset(self):
        super().reset()
        p=self.course
        self.tiles=dict(p.tiles);self.theme=p.theme
        self.level_w=p.width;self.goal=p.goal*T
        self.enemies=[]
        for (x,y),kind in p.enemies.items():
            speed=-.8 if kind=='fish' else -.4 if kind=='bowser' else -ENEMY_SPEED
            self.enemies.append([float(x*T),float((y+1)*T),speed,0.,True,kind])
        self.items=[];self.hazards=[];self.shots=[]
        self.x=float(p.spawn[0]*T+2);self.y=float((p.spawn[1]+1)*T-15)
        self.cam=max(0.,min(self.level_w*T-W,self.x-110))
        self.active_cams=[self.cam]
    def advance(self):self.reset()

class EditorPlayScene(PlayScene):
    def __init__(self,editor):
        Scene.__init__(self,'Builder playtest')
        self.editor=editor;self.mode='solo';self.g2=None
        self.g=BuilderGame(editor.course);self.bind_actors()
    def reset(self,world=1,stage=1):
        self.g=BuilderGame(self.editor.course);self.g2=None;self.bind_actors()
    def advance(self):self.reset()

class EditorScene(Scene):
    TOP_BUTTONS=(
       ('menu','MENU',0,50),('play','PLAY F5',52,65),
       ('save','SAVE AS',119,70),('open','OPEN',191,52),
       ('undo','UNDO',245,51),('redo','REDO',298,51),
       ('new','NEW',351,43),('template','COPY LVL',396,73),
       ('theme','THEME',471,65),('prev','<',538,42),('next','>',582,42))
    def __init__(self):
        super().__init__(BUILDER_TITLE)
        self.course=CourseBlueprint();self.undo_stack=[];self.redo_stack=[]
        self.scroll=0;self.tool='ground';self.drag=None;self.hover=None
        self.last_cell=None;self.status='Paint a course, place a goal, then press F5.'
        self.filename=None;self.saved_snapshot=None;self.prompt=None
        self.surface=pg.Surface((EDITOR_W,EDITOR_H))
        self.ui_font=pg.font.Font(None,18)
        self.ui_small=pg.font.Font(None,15)
    def soundtrack(self):return 'menu',False
    def remember(self):
        self.undo_stack.append(self.course.snapshot());self.undo_stack=self.undo_stack[-64:]
        self.redo_stack.clear()
    def undo(self):
        if self.undo_stack:
            self.redo_stack.append(self.course.snapshot())
            self.course.restore(self.undo_stack.pop());self.status='Undo.'
            self.clamp_scroll()
    def redo(self):
        if self.redo_stack:
            self.undo_stack.append(self.course.snapshot())
            self.course.restore(self.redo_stack.pop());self.status='Redo.'
            self.clamp_scroll()
    def clamp_scroll(self):
        self.scroll=max(0,min(self.scroll,max(0,self.course.width-EDITOR_COLS)))
    def pan(self,n):
        self.scroll+=n;self.clamp_scroll()
    def new(self,template=False):
        self.remember();self.course=CourseBlueprint(template)
        self.scroll=0;self.filename=None;self.saved_snapshot=None;self.status=('Campaign layout copied.' if template else 'New blank course.')
    def change_theme(self):
        self.remember();i=BUILDER_THEMES.index(self.course.theme)
        self.course.theme=BUILDER_THEMES[(i+1)%len(BUILDER_THEMES)]
        self.status='Theme: '+self.course.theme
    def pointer(self,position):
        x,y,w,h=Camera.viewport(*screen.get_size(),EDITOR_W,EDITOR_H)
        px,py=position
        if not (x<=px<x+w and y<=py<y+h):return None
        return (math.floor((px-x)*EDITOR_W/w),math.floor((py-y)*EDITOR_H/h))
    def cell_at(self,pos):
        if pos is None:return None
        x,y=pos
        if not (0<=x<EDITOR_W and EDITOR_TOP<=y<EDITOR_TOP+15*T):return None
        cell=(self.scroll+x//T,(y-EDITOR_TOP)//T)
        return cell if cell[0]<self.course.width else None
    def apply(self,cell,tool):
        if cell is None:return
        x,y=cell;p=self.course
        if not (0<=x<p.width and 0<=y<15):return
        if tool=='spawn':
            p.tiles.pop(cell,None);p.enemies.pop(cell,None);p.spawn=cell
        elif tool=='goal':
            p.goal=x
        elif tool=='erase':
            # Remove both halves when erasing a pipe.
            kind=p.tiles.pop(cell,None);p.enemies.pop(cell,None)
            if kind=='pipeL' and p.tiles.get((x+1,y))=='pipeR':p.tiles.pop((x+1,y))
            if kind=='pipeR' and p.tiles.get((x-1,y))=='pipeL':p.tiles.pop((x-1,y))
        elif tool=='pipe':
            if x+1>=p.width or p.spawn in (cell,(x+1,y)):return
            # Clear old pipe partners before installing a new pair.
            for pt in (cell,(x+1,y)):self.apply(pt,'erase')
            p.tiles[cell]='pipeL';p.tiles[x+1,y]='pipeR'
        elif tool in ENEMY_TOOLS:
            if cell==p.spawn:return
            self.apply(cell,'erase');p.enemies[cell]=tool
        else:
            if cell==p.spawn:return
            self.apply(cell,'erase');p.tiles[cell]=tool
        self.status=f'{dict(BUILDER_TOOLS).get(tool,tool)} at {x},{y}'
    def stroke(self,cell,tool):
        if cell is None:return
        # Fill skipped grid cells during fast drags, without adding extra undo entries.
        if self.last_cell is not None:
            a,b=self.last_cell;dx=cell[0]-a;dy=cell[1]-b;n=max(abs(dx),abs(dy),1)
            for j in range(1,n+1):
                self.apply((round(a+dx*j/n),round(b+dy*j/n)),tool)
        else:self.apply(cell,tool)
        self.last_cell=cell
    def play(self,engine):
        if self.course.goal<=self.course.spawn[0]:
            self.status='Place the goal to the right of the start.';return
        if self.course.spawn in self.course.tiles:
            self.status='Erase the block at the starting position.';return
        self.drag=None;self.last_cell=None
        engine.set_scene(EditorPlayScene(self))
    def dirty(self):
        return self.saved_snapshot is None or self.course.snapshot()!=self.saved_snapshot
    def save_path(self,path,overwrite=False):
        try:
            path=save_kengine(self.course,path,overwrite)
            self.filename=str(path);self.saved_snapshot=self.course.snapshot()
            self.status='Saved: '+path.name
            return True
        except (OSError,ValueError,TypeError) as ex:
            self.status='Save failed: '+str(ex)[:90];return False
    def open_path(self,path):
        try:q=load_kengine(path)
        except (OSError,ValueError,TypeError,UnicodeError,RecursionError) as ex:
            self.status='Open failed: '+str(ex)[:90];return False
        # Swap only after full validation; opening can be undone.
        self.remember();self.course=q;self.filename=str(path);self.saved_snapshot=self.course.snapshot()
        self.scroll=0;self.clamp_scroll();self.status='Opened: '+Path(path).name;return True
    def file_dialog(self,mode):
        self.drag=None;self.last_cell=None
        root=None
        try:
            import tkinter as tk
            from tkinter import filedialog
            root=tk.Tk();root.withdraw()
            try:root.attributes('-topmost',True)
            except tk.TclError:pass
            if mode=='save':
                name=filedialog.asksaveasfilename(parent=root,title=f'{ENGINE} - Save course as .kengine',
                    defaultextension='.kengine',initialfile=Path(self.filename).name if self.filename else 'my_course.kengine',
                    filetypes=[('KENGINE course','*.kengine')],confirmoverwrite=True)
            else:name=filedialog.askopenfilename(parent=root,title=f'{ENGINE} - Open .kengine course',
                    filetypes=[('KENGINE course','*.kengine')])
            if name:
                # Native save-as dialog explicitly confirms overwrite.
                (self.save_path(name,Path(name).suffix.lower()=='.kengine') if mode=='save' else self.open_path(name))
            else:self.status='File dialog cancelled.'
        except Exception:
            # Pygame-only fallback when Tk is absent or desktop dialogs fail.
            self.prompt={'mode':mode,'text':self.filename or ('my_course.kengine' if mode=='save' else ''),'confirm':False}
            pg.key.start_text_input()
        finally:
            if root is not None:
                try:root.destroy()
                except Exception:pass
    def handle_prompt(self,e):
        p=self.prompt
        if e.type==pg.TEXTINPUT:
            p['text']=(p['text']+e.text)[:1024];p['confirm']=False
        if e.type!=pg.KEYDOWN:return
        if e.key==pg.K_ESCAPE:
            self.prompt=None;pg.key.stop_text_input();self.status='File dialog cancelled.'
        elif e.key==pg.K_BACKSPACE:p['text']=p['text'][:-1];p['confirm']=False
        elif e.key==pg.K_a and getattr(e,'mod',0)&pg.KMOD_CTRL:p['text']='';p['confirm']=False
        elif e.key==pg.K_RETURN and p['text'].strip():
            filename=p['text'].strip()
            if p['mode']=='save':
                path=Path(filename).expanduser()
                if path.suffix.lower()!='.kengine':path=path.with_name(path.name+'.kengine')
                if path.exists() and not p['confirm']:
                    p['confirm']=True;return
                ok=self.save_path(path,p['confirm'])
            else:ok=self.open_path(filename)
            if ok:self.prompt=None;pg.key.stop_text_input()
    def button(self,key,engine):
        if key=='menu':engine.set_scene(TitleScene())
        elif key=='play':self.play(engine)
        elif key=='save':self.file_dialog('save')
        elif key=='open':self.file_dialog('open')
        elif key=='undo':self.undo()
        elif key=='redo':self.redo()
        elif key=='new':self.new()
        elif key=='template':self.new(True)
        elif key=='theme':self.change_theme()
        elif key=='prev':self.pan(-12)
        elif key=='next':self.pan(12)
    def handle(self,e,engine):
        global menu_page
        if self.prompt is not None:self.handle_prompt(e);return
        if e.type==pg.KEYDOWN:
            mod=getattr(e,'mod',0)
            if e.key==pg.K_ESCAPE:menu_page='home';engine.set_scene(TitleScene())
            elif e.key==pg.K_F5 or e.key==pg.K_RETURN:self.play(engine)
            elif e.key==pg.K_z and mod&pg.KMOD_CTRL:self.undo()
            elif e.key==pg.K_y and mod&pg.KMOD_CTRL:self.redo()
            elif e.key==pg.K_n and mod&pg.KMOD_CTRL:self.new()
            elif e.key==pg.K_s and mod&pg.KMOD_CTRL:self.file_dialog('save')
            elif e.key==pg.K_o and mod&pg.KMOD_CTRL:self.file_dialog('open')
            elif e.key==pg.K_LEFT:self.pan(-4)
            elif e.key==pg.K_RIGHT:self.pan(4)
            elif e.key==pg.K_PAGEUP:self.pan(-EDITOR_COLS)
            elif e.key==pg.K_PAGEDOWN:self.pan(EDITOR_COLS)
            elif e.key==pg.K_e:self.tool='erase'
            return
        if e.type==pg.MOUSEWHEEL:self.pan(-e.y*4+e.x*4);return
        if e.type==pg.MOUSEBUTTONUP:
            self.drag=None;self.last_cell=None;return
        if e.type not in (pg.MOUSEBUTTONDOWN,pg.MOUSEMOTION):return
        pos=self.pointer(e.pos);self.hover=pos
        if pos is None:
            self.last_cell=None;return
        x,y=pos
        if e.type==pg.MOUSEBUTTONDOWN:
            if e.button in (4,5):self.pan(-4 if e.button==4 else 4);return
            if e.button==1 and y<28:
                for key,_,bx,bw in self.TOP_BUTTONS:
                    if bx<=x<bx+bw:self.button(key,engine);return
            if e.button==1 and 28<=y<EDITOR_TOP:
                n=x//42
                if n<len(BUILDER_TOOLS):self.tool=BUILDER_TOOLS[n][0];self.status='Tool: '+BUILDER_TOOLS[n][1]
                return
            cell=self.cell_at(pos)
            if cell and e.button in (1,3):
                self.remember();self.last_cell=None
                self.drag='erase' if e.button==3 else self.tool
                self.stroke(cell,self.drag)
        elif self.drag:
            cell=self.cell_at(pos)
            if cell:self.stroke(cell,self.drag)
            else:self.last_cell=None
    def label(self,target,label,x,y,color=(245,248,232),small=False):
        target.blit((self.ui_small if small else self.ui_font).render(str(label),False,color),(x,y))
    def icon(self,tool):
        if tool=='goomba':return GOOMBA_WALK[0]
        if tool=='koopa':return koopa
        if tool=='spawn':return mario
        if tool in ('ground','brick','?','M','star','life','step','pipe'):
            return tile_art('pipeL' if tool=='pipe' else tool,self.course.theme)
        im=pg.Surface((16,16),pg.SRCALPHA)
        if tool=='erase':
            pg.draw.polygon(im,(248,93,104),[(2,10),(10,2),(15,7),(7,15)])
            pg.draw.line(im,(255,235,220),(7,5),(12,10),3)
        elif tool=='goal':
            pg.draw.rect(im,(246,245,215),(6,1,2,15))
            pg.draw.polygon(im,(255,230,78),[(8,2),(15,4),(8,8)])
        elif tool=='fish':
            pg.draw.ellipse(im,(236,82,31),(0,3,14,10));pg.draw.circle(im,(255,255,235),(4,6),2)
        elif tool=='bowser':
            pg.draw.ellipse(im,(31,154,67),(1,1,14,14));pg.draw.rect(im,(242,173,67),(0,7,10,7))
        return im
    def draw(self,target=None):
        t=self.surface
        t.fill((38,55,76))
        # Yellow/orange header and palette evoke a maker workstation.
        pg.draw.rect(t,(249,197,58),(0,0,EDITOR_W,28))
        for key,label,x,w in self.TOP_BUTTONS:
            color=(28,142,90) if key=='play' else (149,94,30)
            if key=='menu':color=(51,75,99)
            pg.draw.rect(t,color,(x+1,3,w-2,22),border_radius=5)
            self.label(t,label,x+5,7,small=True)
        pg.draw.rect(t,(255,220,79),(0,28,EDITOR_W,44))
        for i,(tool,label) in enumerate(BUILDER_TOOLS):
            x=i*42
            pg.draw.rect(t,(255,252,226) if tool==self.tool else (236,190,67),(x+1,30,40,40),border_radius=9)
            if tool==self.tool:pg.draw.rect(t,(236,92,28),(x+1,30,40,40),2,border_radius=5)
            im=self.icon(tool);t.blit(im,(x+13,32))
            short={'?':'Coin','M':'Power','goomba':'Goomba','bowser':'Boss'}.get(tool,label)
            self.label(t,short,x+3,53,(42,38,32),True)
        area=pg.Rect(0,EDITOR_TOP,EDITOR_W,15*T)
        t.blit(pg.transform.scale(BACKDROPS[self.course.theme],area.size),area.topleft)
        p=self.course
        for col in range(EDITOR_COLS):
            x=self.scroll+col
            for y in range(15):
                key=(x,y);pos=(col*T,EDITOR_TOP+y*T)
                if key in p.tiles:t.blit(tile_art(p.tiles[key],p.theme),pos)
                if key in p.enemies:
                    im=self.icon(p.enemies[key]);t.blit(im,(pos[0],pos[1]+16-im.get_height()))
        # Grid, start marker and goal marker are editor-only overlays.
        for x in range(0,EDITOR_W+1,T):pg.draw.line(t,(78,128,155),(x,EDITOR_TOP),(x,EDITOR_TOP+15*T),1)
        for y in range(EDITOR_TOP,EDITOR_TOP+15*T+1,T):pg.draw.line(t,(78,128,155),(0,y),(EDITOR_W,y),1)
        x,y=p.spawn;xx=(x-self.scroll)*T;yy=EDITOR_TOP+y*T
        if 0<=xx<EDITOR_W:
            t.blit(mario,(xx,yy));pg.draw.rect(t,(39,211,98),(xx,yy,T,T),2)
            self.label(t,'START',xx,yy-12,(239,255,219),True)
        gx=(p.goal-self.scroll)*T
        if 0<=gx<EDITOR_W:
            pg.draw.line(t,(255,231,73),(gx+8,EDITOR_TOP+16),(gx+8,EDITOR_TOP+15*T-1),3)
            self.label(t,'GOAL',gx+10,EDITOR_TOP+16,(255,243,117),True)
        hover=self.cell_at(self.hover)
        if hover:
            x,y=hover;pg.draw.rect(t,(255,245,100),((x-self.scroll)*T,EDITOR_TOP+y*T,T,T),2)
        # Minimap + current course statistics.
        bar_y=318
        pg.draw.rect(t,(17,34,52),(8,bar_y,624,10))
        for x in range(p.width):
            if any((x,y) in p.tiles for y in range(13,15)):
                xx=8+int(x*624/p.width);pg.draw.rect(t,(83,174,63),(xx,bar_y,3,10))
        xx=8+int(self.scroll*624/p.width);ww=max(1,int(EDITOR_COLS*624/p.width))
        pg.draw.rect(t,(255,236,127),(xx,bar_y,ww,10),2)
        self.label(t,f'{ENGINE} by {STUDIO} | {p.theme.upper()} | COL {self.scroll+1}-{min(p.width,self.scroll+EDITOR_COLS)} | '+('UNSAVED' if self.dirty() else 'SAVED'),8,332,small=True)
        self.label(t,'Original game: Nintendo',470,347,(255,218,100),True)
        status=self.status
        while self.ui_small.size(status)[0]>450:status=status[:-1]
        self.label(t,status,8,347,(220,234,242),True)
        if self.prompt:
            r=pg.Rect(46,113,548,120)
            pg.draw.rect(t,(25,40,56),r,border_radius=8)
            pg.draw.rect(t,(255,211,84),r,2,border_radius=8)
            self.label(t,(f'{ENGINE} - Save As .kengine' if self.prompt['mode']=='save' else f'{ENGINE} - Open .kengine'),58,125)
            pg.draw.rect(t,(238,244,246),(58,151,524,27),border_radius=4)
            self.label(t,self.prompt['text'][-76:],64,158,(32,43,52))
            self.label(t,('File exists! ENTER again to replace.' if self.prompt['confirm'] else 'Enter a path. ENTER to confirm | ESC to cancel | Ctrl+A clear'),58,187,(255,229,127),True)
            self.label(t,self.status[:94],58,206,(222,237,247),True)
        return t

class Module:
    name='Module'
    def __init__(self,engine):self.engine=engine
    def shutdown(self):pass

class InputSystem(Module):
    name='Input'
    def __init__(self,engine):
        super().__init__(engine);self.clear()
    def clear(self):self.edges=[False]*4
    def handle(self,event):
        global music_enabled,menu_index,menu_page,selected_world,selected_stage,HUD_STYLE
        e=event;engine=self.engine
        if e.type==pg.QUIT:engine.running=False;return
        if e.type==getattr(pg,'WINDOWFOCUSLOST',-1):
            self.clear()
            if isinstance(engine.scene,EditorScene):engine.scene.drag=None;engine.scene.last_cell=None
            return
        if isinstance(engine.scene,EditorScene):
            engine.scene.handle(e,engine);return
        if e.type!=pg.KEYDOWN:return
        key=e.key
        if key==pg.K_m:
            music_enabled=not music_enabled;return
        if key==pg.K_F2:
            HUD_STYLE='beta' if HUD_STYLE=='maker' else 'maker';return
        if isinstance(engine.scene,TitleScene):
            if key==pg.K_ESCAPE:
                if menu_page!='home':menu_page='home'
                else:engine.running=False
            elif menu_page=='home':
                if key==pg.K_UP:menu_index=(menu_index-1)%len(menu_options)
                elif key==pg.K_DOWN:menu_index=(menu_index+1)%len(menu_options)
                elif key==pg.K_RETURN:
                    if menu_index in (0,1,2):
                        engine.set_scene(PlayScene(('solo','multi','boo')[menu_index]))
                    elif menu_index==3:
                        if engine.editor is None:engine.editor=EditorScene()
                        engine.set_scene(engine.editor)
                    elif menu_index==4:menu_page='world'
                    elif menu_index==5:menu_page='help'
                    else:engine.running=False
            elif menu_page=='world':
                if key==pg.K_LEFT:selected_world=(selected_world-2)%8+1
                elif key==pg.K_RIGHT:selected_world=selected_world%8+1
                elif key==pg.K_UP:selected_stage=selected_stage%4+1
                elif key==pg.K_DOWN:selected_stage=(selected_stage-2)%4+1
                elif key==pg.K_RETURN:
                    engine.set_scene(PlayScene('solo',selected_world,selected_stage));menu_page='home'
            return
        if key==pg.K_ESCAPE:
            menu_page='home'
            engine.set_scene(engine.scene.editor if isinstance(engine.scene,EditorPlayScene) else TitleScene())
            return
        if key==pg.K_F5 and isinstance(engine.scene,EditorPlayScene):
            engine.set_scene(engine.scene.editor);return
        if key in (pg.K_z,pg.K_SPACE,pg.K_UP):self.edges[0]=True
        if key==pg.K_x:self.edges[1]=True
        if key in (pg.K_w,pg.K_f):self.edges[2]=True
        if key==pg.K_g:self.edges[3]=True
        if key==pg.K_RETURN:
            if isinstance(engine.scene,EditorPlayScene) and engine.scene.g.state=='win':
                engine.set_scene(engine.scene.editor)
            else:engine.scene.advance()
    def consume(self):
        r=tuple(self.edges);self.clear();return r

class PhysicsSystem(Module):
    name='Physics'
    def step(self,keys):
        scene=self.engine.scene
        if isinstance(scene,PlayScene):
            scene.step(keys,self.engine.get_system('Input').consume())
        else:self.engine.get_system('Input').clear()

class AudioSource(Component):
    def __init__(self):
        super().__init__()
        self.clip=None
    def play(self,clip,fast=False):
        self.clip=clip
        music(clip,fast)
    def stop(self):
        self.clip=None;music(None)

class AudioSystem(Module):
    """Optional RAM-only sound module using the supplied synthesizer."""
    name='Audio'
    def __init__(self,engine):
        super().__init__(engine)
        self.listener=Actor('Main audio listener')
        self.source=self.listener.add_component(AudioSource())
    def update(self):
        name,fast=self.engine.scene.soundtrack()
        self.source.play(name,fast)
    def shutdown(self):self.source.stop()

class RenderSystem(Module):
    name='Render'
    def __init__(self,engine):
        super().__init__(engine)
        self.left=pg.Surface((W,H))
        self.right=pg.Surface((W,H))
        self.canvas=pg.Surface((W*2,H))
    def draw(self,present=True):
        scene=self.engine.scene
        if isinstance(scene,TitleScene):
            scene.draw(self.left);out=self.left
        elif isinstance(scene,EditorScene):
            out=scene.draw()
        else:
            scene.renderers[0].draw(self.left)
            if scene.mode=='boo':scene.draw_ghost(self.left)
            if scene.mode=='multi':
                scene.renderers[1].draw(self.right)
                self.canvas.blit(self.left,(0,0));self.canvas.blit(self.right,(W,0))
                pg.draw.line(self.canvas,(255,255,255),(W,0),(W,H))
                out=self.canvas
            else:out=self.left
        if present:
            screen.fill((0,0,0));x,y,w,h=Camera.viewport(*screen.get_size(),*out.get_size())
            screen.blit(pg.transform.scale(out,(w,h)),(x,y));pg.display.flip()
        return out

class Engine:
    """Fixed-timestep module scheduler, based on Thunder's documented API model."""
    STEP=1/FPS
    def __init__(self,with_audio=True):
        self.running=True;self.scene=TitleScene();self.editor=None
        self.modules={};self.accumulator=0.;self.simulation_steps=0
        for module in (InputSystem,PhysicsSystem,RenderSystem):
            self.add_module(module(self))
        if with_audio:self.add_module(AudioSystem(self))
    def add_module(self,module):self.modules[module.name]=module
    def get_system(self,name):return self.modules.get(name)
    def set_scene(self,scene):
        self.scene=scene;self.get_system('Input').clear()
        pg.display.set_caption(BUILDER_TITLE if isinstance(scene,EditorScene) else TITLE)
    def advance(self,elapsed,keys):
        # Simulate fixed 60 Hz steps; cap long pauses to avoid a catch-up spiral.
        self.accumulator+=max(0.,min(.25,elapsed))
        count=0
        while self.accumulator+1e-10>=self.STEP:
            self.get_system('Physics').step(keys)
            self.accumulator-=self.STEP
            self.simulation_steps+=1;count+=1
        return count
    def run(self):
        try:
            while self.running:
                elapsed=clock.tick(FPS)/1000.
                for e in pg.event.get():self.get_system('Input').handle(e)
                if not self.running:break
                self.advance(elapsed,pg.key.get_pressed())
                audio=self.get_system('Audio')
                if audio:audio.update()
                self.get_system('Render').draw()
        finally:
            self.shutdown()
    def shutdown(self):
        for module in reversed(tuple(self.modules.values())):module.shutdown()
        pg.quit()

def selftest():
    """In-process smoke test, no game/resource files required."""
    class Keys:
        def __init__(self,*codes):self.codes=set(codes)
        def __getitem__(self,k):return k in self.codes
    e=Engine()
    try:
        assert FILES is False
        # Regression: falling onto a moving shell must stop it, not kill it.
        for direction in (-1, 1):
            g = Game()
            g.tiles.clear(); g.items.clear(); g.hazards.clear()
            g.theme = 'overworld'
            g.x, g.y = 100.0, 130.0
            g.vy = 3.0
            shell_enemy = [100.0 - direction * SHELL_SPEED, 160.0,
                           direction * SHELL_SPEED, 0.0, True, 'shell']
            g.enemies = [shell_enemy]
            g.update(Keys(), False, False)
            assert shell_enemy[2] == 0, 'Stomp must stop the moving shell'
            assert shell_enemy[4] is True, 'Moving shell must survive a stomp'
            assert g.vy == STOMP_BOUNCE and g.state == 'play', 'Player must bounce safely'
        assert e.get_system('Render').draw(False).get_size()==(W,H)
        e.set_scene(PlayScene('solo'))
        x=e.scene.g.x
        for _ in range(120):e.advance(1/120,Keys(pg.K_RIGHT))
        assert e.simulation_steps==60 and e.scene.g.x>x
        assert len(e.scene.actors)==2
        for world in range(1,9):
            for stage in range(1,5):
                e.set_scene(PlayScene('solo',world,stage))
                e.get_system('Render').draw(False)
        e.set_scene(PlayScene('multi'))
        a,b=e.scene.g,e.scene.g2;ax,bx=a.x,b.x
        for _ in range(12):e.advance(1/60,Keys(pg.K_RIGHT))
        assert a.x>ax and b.x==bx
        ax,bx=a.x,b.x
        for _ in range(12):e.advance(1/60,Keys(pg.K_d))
        assert b.x>bx
        assert e.get_system('Render').draw(False).get_size()==(W*2,H)
        e.set_scene(PlayScene('boo'))
        e.advance(1/60,Keys())
        assert e.scene.boo>40 and e.scene.ghost.transform.x>40
        e.get_system('Render').draw(False)
        e.get_system('Audio').update()
        assert e.get_system('Audio').source.clip=='overworld'
        q=EditorScene();e.editor=q;e.set_scene(q)
        assert e.get_system('Render').draw(False).get_size()==(EDITOR_W,EDITOR_H)
        q.remember();q.apply((6,11),'?');q.apply((8,12),'goomba');q.apply((10,12),'pipe')
        assert q.course.tiles[(6,11)]=='?' and q.course.enemies[(8,12)]=='goomba'
        q.undo();assert (6,11) not in q.course.tiles and not q.course.enemies
        q.redo();assert q.course.tiles[(6,11)]=='?'
        snap=q.course.snapshot();q.play(e)
        assert isinstance(e.scene,EditorPlayScene)
        assert e.scene.g.tiles[(6,11)]=='?'
        e.scene.g.tiles[(6,11)]='used';e.scene.g.reset()
        assert e.scene.g.tiles[(6,11)]=='?' and q.course.snapshot()==snap
        e.get_system('Input').handle(pg.event.Event(pg.KEYDOWN,key=pg.K_ESCAPE))
        assert e.scene is q
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'test.kengine'
            assert q.save_path(path)
            assert load_kengine(path).snapshot()==q.course.snapshot()
            q.apply((30,10),'brick');assert q.dirty()
            assert q.open_path(path) and not q.dirty()
            bad=Path(tmp)/'invalid.kengine';bad.write_text('{"format":"KENGINE","version":99}')
            before=q.course.snapshot();assert not q.open_path(bad) and q.course.snapshot()==before
        return 'PASS: fixed 60 Hz, course renderer, co-op, editor, KENGINE roundtrip, invalid-file rejection and moving-shell stomp.'
    finally:e.shutdown()

if __name__=='__main__':
    if '--selftest' in sys.argv:print(selftest())
    else:Engine().run()
