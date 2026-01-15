import pygame
import sys
import math
import random
import time
import os

# --- CONFIGURACIÓN INICIAL ---
pygame.init()
pygame.mixer.init()

NOMBRE_ALUMNO = "Jaime Verdugo"

# --- COLORES ---
NEGRO = (0, 0, 0)
BLANCO = (255, 255, 255)
GRIS = (128, 128, 128)
VERDE_OSCURO = (34, 100, 34)
VERDE_CLARO = (50, 200, 50)
MADERA_CLARA = (210, 180, 140)
MADERA_OSCURA = (101, 67, 33)
AZUL_J1 = (50, 100, 255) 
ROJO_IA = (255, 50, 50)  
AZUL_UI = (50, 50, 150)
ROJO_UI = (150, 50, 50)
DORADO = (255, 215, 0)
CYAN_LASER = (0, 255, 255)

# --- FÍSICA ---
FRICCION = 0.965
ELASTICIDAD = 0.75
MAX_DISTANCIA_ARRASTRE = 200 
FACTOR_FUERZA = 0.18
TAMANO_BOLA = 24
RADIO = TAMANO_BOLA // 2
MARCO_GROSOR = 20

# --- PANTALLA ---
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
ANCHO, ALTO = screen.get_size()
pygame.display.set_caption(f"Minigolf Tournament - {NOMBRE_ALUMNO}")
clock = pygame.time.Clock()

# --- RECURSOS ---
font_small = pygame.font.SysFont("Arial", 30, bold=True)
font_big = pygame.font.SysFont("Arial", 80, bold=True)

# Rutas Absolutas para evitar fallos
ruta_script = os.path.dirname(os.path.abspath(__file__))
CARPETA = os.path.join(ruta_script, "assets")

def cargar_sonido(nombre):
    path = os.path.join(CARPETA, nombre)
    try: return pygame.mixer.Sound(path)
    except: return None

snd_hit = cargar_sonido("hit.wav")
snd_cup = cargar_sonido("cup.wav")
snd_wall = cargar_sonido("wall.wav")

# MÚSICA DE FONDO
try:
    ruta_musica = os.path.join(CARPETA, "music.mp3")
    pygame.mixer.music.load(ruta_musica)
    pygame.mixer.music.set_volume(0.3)
    pygame.mixer.music.play(-1) # Bucle infinito
except:
    print("Aviso: No se encontró music.mp3")

img_fondo = None
try:
    path_fondo = os.path.join(CARPETA, "fondo_cesped.jpg")
    fondo_temp = pygame.image.load(path_fondo).convert()
    img_fondo = pygame.transform.smoothscale(fondo_temp, (ANCHO, ALTO))
except: pass

# --- CLASES ---

class Pelota(pygame.sprite.Sprite):
    def __init__(self, x, y, es_ia=False):
        super().__init__()
        self.pos_x = float(x)
        self.pos_y = float(y)
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.es_ia = es_ia
        
        self.image = pygame.Surface((TAMANO_BOLA, TAMANO_BOLA), pygame.SRCALPHA)
        color = ROJO_IA if es_ia else AZUL_J1
        
        pygame.draw.circle(self.image, (0,0,0, 100), (RADIO+2, RADIO+2), RADIO)
        pygame.draw.circle(self.image, color, (RADIO, RADIO), RADIO)
        pygame.draw.circle(self.image, BLANCO, (RADIO-4, RADIO-4), 3)
        
        self.rect = self.image.get_rect(center=(x, y))

    def update(self, paredes):
        self.pos_x += self.vel_x
        self.pos_y += self.vel_y
        self.vel_x *= FRICCION
        self.vel_y *= FRICCION
        
        if math.hypot(self.vel_x, self.vel_y) < 0.05:
            self.vel_x, self.vel_y = 0, 0

        self.rect.centerx = int(self.pos_x)
        self.rect.centery = int(self.pos_y)

        hit = False
        if self.rect.left < MARCO_GROSOR: 
            self.pos_x = MARCO_GROSOR + RADIO; self.vel_x *= -ELASTICIDAD; hit = True
        if self.rect.right > ANCHO - MARCO_GROSOR: 
            self.pos_x = ANCHO - MARCO_GROSOR - RADIO; self.vel_x *= -ELASTICIDAD; hit = True
        if self.rect.top < MARCO_GROSOR: 
            self.pos_y = MARCO_GROSOR + RADIO; self.vel_y *= -ELASTICIDAD; hit = True
        if self.rect.bottom > ALTO - MARCO_GROSOR: 
            self.pos_y = ALTO - MARCO_GROSOR - RADIO; self.vel_y *= -ELASTICIDAD; hit = True
        
        hits_pared = pygame.sprite.spritecollide(self, paredes, False)
        for pared in hits_pared:
            self.resolver_colision_pared(pared)
            hit = True

        if hit and (abs(self.vel_x) > 0.5 or abs(self.vel_y) > 0.5):
            if snd_wall: snd_wall.play()

    def resolver_colision_pared(self, pared):
        dx = self.rect.centerx - pared.rect.centerx
        dy = self.rect.centery - pared.rect.centery
        overlap_x = (self.rect.width + pared.rect.width) / 2 - abs(dx)
        overlap_y = (self.rect.height + pared.rect.height) / 2 - abs(dy)

        if overlap_x < overlap_y:
            if dx > 0: self.pos_x += overlap_x
            else: self.pos_x -= overlap_x
            self.vel_x *= -ELASTICIDAD
        else:
            if dy > 0: self.pos_y += overlap_y
            else: self.pos_y -= overlap_y
            self.vel_y *= -ELASTICIDAD
        
        self.rect.centerx = int(self.pos_x)
        self.rect.centery = int(self.pos_y)

class Obstaculo(pygame.sprite.Sprite):
    def __init__(self, x, y, w, h):
        super().__init__()
        self.image = pygame.Surface((w, h))
        self.image.fill(MADERA_CLARA)
        pygame.draw.rect(self.image, MADERA_OSCURA, (0,0,w,h), 4)
        pygame.draw.line(self.image, MADERA_OSCURA, (0,0), (w,h), 2)
        pygame.draw.line(self.image, MADERA_OSCURA, (w,0), (0,h), 2)
        self.rect = self.image.get_rect(topleft=(x, y))

class Hoyo(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        s = 34 
        self.image = pygame.Surface((s, s), pygame.SRCALPHA)
        pygame.draw.circle(self.image, (10, 10, 10), (s//2, s//2), s//2)
        pygame.draw.circle(self.image, (200, 200, 200), (s//2, s//2), s//2, 2)
        self.rect = self.image.get_rect(center=(x, y))

# --- MOTOR DE I.A. "GOD MODE" ---

class SimuladorFisico:
    def __init__(self, start_x, start_y, paredes_reales):
        self.pos_x = float(start_x)
        self.pos_y = float(start_y)
        self.rect = pygame.Rect(0, 0, TAMANO_BOLA, TAMANO_BOLA)
        self.rect.center = (int(start_x), int(start_y))
        self.vel_x = 0
        self.vel_y = 0
        self.paredes = paredes_reales

    def simular_tiro(self, fuerza, angulo, hoyo_rect):
        self.vel_x = math.cos(angulo) * fuerza
        self.vel_y = math.sin(angulo) * fuerza
        pasos = 0
        MAX_PASOS = 350 
        
        while pasos < MAX_PASOS:
            pasos += 1
            self.pos_x += self.vel_x
            self.pos_y += self.vel_y
            self.vel_x *= FRICCION
            self.vel_y *= FRICCION
            
            if math.hypot(self.vel_x, self.vel_y) < 0.1: break
            self.rect.centerx = int(self.pos_x)
            self.rect.centery = int(self.pos_y)
            
            dist_hoyo = math.hypot(self.rect.centerx - hoyo_rect.centerx, 
                                   self.rect.centery - hoyo_rect.centery)
            
            if dist_hoyo < 15 and math.hypot(self.vel_x, self.vel_y) < 10:
                return True, 0 
            
            if self.rect.left < MARCO_GROSOR: 
                self.pos_x = MARCO_GROSOR + RADIO; self.vel_x *= -ELASTICIDAD
            if self.rect.right > ANCHO - MARCO_GROSOR: 
                self.pos_x = ANCHO - MARCO_GROSOR - RADIO; self.vel_x *= -ELASTICIDAD
            if self.rect.top < MARCO_GROSOR: 
                self.pos_y = MARCO_GROSOR + RADIO; self.vel_y *= -ELASTICIDAD
            if self.rect.bottom > ALTO - MARCO_GROSOR: 
                self.pos_y = ALTO - MARCO_GROSOR - RADIO; self.vel_y *= -ELASTICIDAD
            
            hit_index = self.rect.collidelist([p.rect for p in self.paredes])
            if hit_index != -1:
                pared_rect = self.paredes.sprites()[hit_index].rect
                dx = self.rect.centerx - pared_rect.centerx
                dy = self.rect.centery - pared_rect.centery
                ox = (self.rect.width + pared_rect.width)/2 - abs(dx)
                oy = (self.rect.height + pared_rect.height)/2 - abs(dy)
                
                if ox < oy:
                    if dx > 0: self.pos_x += ox
                    else: self.pos_x -= ox
                    self.vel_x *= -ELASTICIDAD
                else:
                    if dy > 0: self.pos_y += oy
                    else: self.pos_y -= oy
                    self.vel_y *= -ELASTICIDAD
                self.rect.center = (int(self.pos_x), int(self.pos_y))

        dist_final = math.hypot(self.rect.centerx - hoyo_rect.centerx, 
                                self.rect.centery - hoyo_rect.centery)
        return False, dist_final

def calcular_tiro_god_mode(bola_real, hoyo_real, grupo_paredes):
    mejor_angulo = 0
    mejor_fuerza = 0
    distancia_record = 999999
    hoyo_encontrado = False
    
    fuerzas_a_probar = [22.0, 18.0, 14.0] 
    angulos_candidatos = range(0, 360, 4)
    
    start_x = bola_real.rect.centerx
    start_y = bola_real.rect.centery
    sim = SimuladorFisico(start_x, start_y, grupo_paredes)
    
    for fuerza in fuerzas_a_probar:
        if hoyo_encontrado: break
        for ang_grado in angulos_candidatos:
            rads = math.radians(ang_grado)
            sim.pos_x = start_x
            sim.pos_y = start_y
            sim.rect.center = (start_x, start_y)
            entro, dist_final = sim.simular_tiro(fuerza, rads, hoyo_real.rect)
            
            if entro:
                mejor_angulo = rads; mejor_fuerza = fuerza; hoyo_encontrado = True; break
            
            if dist_final < distancia_record:
                distancia_record = dist_final; mejor_angulo = rads; mejor_fuerza = fuerza
    
    vel_x = math.cos(mejor_angulo) * mejor_fuerza
    vel_y = math.sin(mejor_angulo) * mejor_fuerza
    return vel_x, vel_y

# --- DISEÑO DE MAPAS ---
def crear_mapas():
    cx, cy = ANCHO//2, ALTO//2
    return [
        { 
            'name': "Dos Caminos", 'max_golpes': 5,
            'start': (150, cy), 'hole': (ANCHO-150, cy),
            'obs': [ (cx-100, cy-50, 200, 100), (cx-100, 0, 20, 250), (cx+80, ALTO-250, 20, 250) ] 
        },
        { 
            'name': "La Habitación Cerrada", 'max_golpes': 6,
            'start': (150, ALTO-150), 'hole': (ANCHO-150, 150),
            'obs': [ 
                (cx-150, cy-150, 320, 20), (cx-150, cy+150, 320, 20), 
                (cx-150, cy-150, 20, 320), (cx+150, cy-150, 20, 100), 
                (cx+150, cy+50, 20, 120), (cx-50, cy-50, 80, 80)
            ] 
        },
        { 
            'name': "El Pasillo de la Muerte", 'max_golpes': 5,
            'start': (100, ALTO//2), 'hole': (ANCHO-100, ALTO//2),
            'obs': [ (300, 0, 40, ALTO*0.6), (600, ALTO*0.4, 40, ALTO), (900, 0, 40, ALTO*0.6) ] 
        },
        { 
            'name': "El Laberinto Espiral", 'max_golpes': 8,
            'start': (cx, ALTO-100), 'hole': (cx, cy),
            'obs': [ 
                (cx-200, cy-200, 400, 20), (cx-200, cy-200, 20, 400), 
                (cx+180, cy-200, 20, 400), (cx-200, cy+180, 300, 20), 
                (cx-100, cy-100, 200, 20), (cx-100, cy-100, 20, 200), 
            ] 
        },
        { 
            'name': "Pinball", 'max_golpes': 4,
            'start': (100, cy), 'hole': (ANCHO-100, cy),
            'obs': [ 
                (cx, cy-200, 50, 50), (cx, cy+150, 50, 50), 
                (cx-150, cy, 30, 150), (cx+150, cy-150, 30, 150),
                (300, 100, 50, 50), (ANCHO-300, ALTO-100, 50, 50)
            ] 
        }
    ]

# --- VARIABLES ---
MENU, JUGANDO, RESULTADO, FINAL = 0, 1, 2, 3
estado = MENU
modo = "PVP"
mapas = []
idx_mapa = 0
turno = 1
golpes = {1:0, 2:0}
total = {1:0, 2:0}
timer_ia = 0
ia_pensando = False
timer_transicion = 0
resultado_texto = ""
turn_cooldown = 0 

sprites = pygame.sprite.Group()
paredes = pygame.sprite.Group()
bola = None
hoyo = None

def cargar_nivel():
    global bola, hoyo
    sprites.empty(); paredes.empty()
    datos = mapas[idx_mapa]
    hoyo = Hoyo(*datos['hole'])
    sprites.add(hoyo)
    for o in datos['obs']:
        obs = Obstaculo(*o)
        paredes.add(obs); sprites.add(obs)
    es_ia = (turno == 2 and modo == "CPU")
    bola = Pelota(datos['start'][0], datos['start'][1], es_ia)
    sprites.add(bola)

def cambiar_turno(nuevo_turno):
    global turno, turn_cooldown, bola, drag, start_drag
    turno = nuevo_turno
    drag = False; start_drag = (0,0)
    pygame.event.clear()
    turn_cooldown = pygame.time.get_ticks()
    bola.kill()
    datos = mapas[idx_mapa]
    es_ia = (turno == 2 and modo == "CPU")
    bola = Pelota(datos['start'][0], datos['start'][1], es_ia)
    sprites.add(bola)

# --- BUCLE PRINCIPAL ---
run = True
drag = False
start_drag = (0,0)

while run:
    try: eventos = pygame.event.get()
    except: eventos = []
    
    for e in eventos:
        if e.type == pygame.QUIT: run = False
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE: run = False

    if estado == MENU:
        screen.fill(NEGRO)
        for i in range(0, ALTO, 20):
            c = (0, 50 + (i//5)%100, 0)
            pygame.draw.line(screen, c, (0,i), (ANCHO,i), 2)
            
        tit = font_big.render("MINIGOLF GOD MODE", True, DORADO)
        screen.blit(tit, (ANCHO//2 - tit.get_width()//2, 150))
        mx, my = pygame.mouse.get_pos()
        b1 = pygame.Rect(ANCHO//2-200, 400, 400, 80)
        b2 = pygame.Rect(ANCHO//2-200, 550, 400, 80)
        c1 = AZUL_UI if b1.collidepoint(mx,my) else GRIS
        c2 = ROJO_UI if b2.collidepoint(mx,my) else GRIS
        pygame.draw.rect(screen, c1, b1, border_radius=15)
        pygame.draw.rect(screen, c2, b2, border_radius=15)
        pygame.draw.rect(screen, BLANCO, b1, 3, 15)
        pygame.draw.rect(screen, BLANCO, b2, 3, 15)
        t1 = font_small.render("1 vs 1 (Amigo)", True, BLANCO)
        t2 = font_small.render("1 vs I.A. INFALIBLE", True, BLANCO)
        screen.blit(t1, (b1.centerx - t1.get_width()//2, b1.centery - 10))
        screen.blit(t2, (b2.centerx - t2.get_width()//2, b2.centery - 10))
        
        if pygame.mouse.get_pressed()[0]:
            if b1.collidepoint(mx, my): modo = "PVP"; start=True
            elif b2.collidepoint(mx, my): modo = "CPU"; start=True
            if 'start' in locals():
                pygame.event.clear()
                time.sleep(0.3)
                mapas = crear_mapas(); random.shuffle(mapas)
                idx_mapa, turno = 0, 1
                golpes = {1:0, 2:0}; total = {1:0, 2:0}
                cargar_nivel()
                estado = JUGANDO
                turn_cooldown = pygame.time.get_ticks()
                del start

    elif estado == JUGANDO:
        current_time = pygame.time.get_ticks()
        input_bloqueado = (current_time - turn_cooldown < 500)
        es_ia = (modo == "CPU" and turno == 2)
        max_mapa = mapas[idx_mapa]['max_golpes']
        
        if bola.vel_x == 0 and bola.vel_y == 0:
            if golpes[turno] >= max_mapa:
                total[turno] += golpes[turno]
                if turno == 1: cambiar_turno(2); golpes[1] = 0
                else: golpes[2] = 0; estado = RESULTADO; timer_transicion = current_time; resultado_texto = "¡LÍMITE!"

        if es_ia and bola.vel_x == 0 and bola.vel_y == 0 and not ia_pensando and golpes[turno] < max_mapa:
            ia_pensando = True
            timer_ia = current_time
        if ia_pensando and current_time - timer_ia > 800: 
            vx, vy = calcular_tiro_god_mode(bola, hoyo, paredes)
            bola.vel_x = vx; bola.vel_y = vy
            golpes[turno] += 1
            if snd_hit: snd_hit.play()
            ia_pensando = False

        if not es_ia and not ia_pensando and golpes[turno] < max_mapa and not input_bloqueado:
            for e in eventos:
                if bola.vel_x == 0 and bola.vel_y == 0:
                    if e.type == pygame.MOUSEBUTTONDOWN:
                        drag = True; start_drag = pygame.mouse.get_pos()
                    if e.type == pygame.MOUSEBUTTONUP and drag:
                        drag = False; end = pygame.mouse.get_pos()
                        dx = start_drag[0] - end[0]; dy = start_drag[1] - end[1]
                        dist = math.hypot(dx, dy)
                        dist_final = min(dist, MAX_DISTANCIA_ARRASTRE)
                        if dist > 0:
                            scale = dist_final / dist; dx *= scale; dy *= scale
                        bola.vel_x = dx * FACTOR_FUERZA
                        bola.vel_y = dy * FACTOR_FUERZA
                        golpes[turno] += 1
                        if snd_hit: snd_hit.play()

        sprites.update(paredes)

        if math.hypot(bola.rect.centerx - hoyo.rect.centerx, bola.rect.centery - hoyo.rect.centery) < 15 and math.hypot(bola.vel_x, bola.vel_y) < 8:
            if snd_cup: snd_cup.play()
            total[turno] += golpes[turno]
            if turno == 1: cambiar_turno(2)
            else: estado = RESULTADO; timer_transicion = current_time; resultado_texto = "¡HOYO!"

        if img_fondo: screen.blit(img_fondo, (0,0))
        else: screen.fill(VERDE_OSCURO)
        screen.blit(hoyo.image, hoyo.rect)
        for p in paredes: screen.blit(p.image, p.rect)
        pygame.draw.rect(screen, MADERA_OSCURA, (0,0,ANCHO,ALTO), MARCO_GROSOR)
        
        if drag and not es_ia and bola.vel_x == 0 and bola.vel_y == 0:
            mx, my = pygame.mouse.get_pos()
            dx = mx - bola.rect.centerx; dy = my - bola.rect.centery
            dist = math.hypot(dx, dy)
            limit = min(dist, MAX_DISTANCIA_ARRASTRE)
            ratio = limit / MAX_DISTANCIA_ARRASTRE
            r = int(255 * ratio); g = int(255 * (1 - ratio))
            angle = math.atan2(dy, dx)
            ex = bola.rect.centerx + math.cos(angle) * limit
            ey = bola.rect.centery + math.sin(angle) * limit
            pygame.draw.line(screen, (r,g,0), bola.rect.center, (ex, ey), 4)
            pygame.draw.circle(screen, (r,g,0), (int(ex), int(ey)), 5)
            if dist > 0:
                scale = limit / dist
                fx = bola.rect.centerx - (dx * scale)
                fy = bola.rect.centery - (dy * scale)
                pygame.draw.line(screen, BLANCO, bola.rect.center, (fx, fy), 2)

        screen.blit(bola.image, bola.rect)
        
        ui_box = pygame.Surface((320, 140)); ui_box.set_alpha(200); ui_box.fill(NEGRO)
        screen.blit(ui_box, (30, 30))
        nm = "JUGADOR 1" if turno == 1 else ("IA MAESTRA" if modo=="CPU" else "JUGADOR 2")
        col_nm = AZUL_J1 if turno == 1 else (ROJO_IA if modo=="CPU" else BLANCO)
        screen.blit(font_small.render(mapas[idx_mapa]['name'], True, DORADO), (40, 40))
        screen.blit(font_small.render(f"Turno: {nm}", True, col_nm), (40, 70))
        gtxt = f"Golpes: {golpes[turno]} / {max_mapa}"
        col_g = BLANCO
        if golpes[turno] >= max_mapa - 1: col_g = ROJO_UI
        screen.blit(font_small.render(gtxt, True, col_g), (40, 100))
        if ia_pensando: screen.blit(font_small.render("CALCULANDO...", True, CYAN_LASER), (40, 130))
        if input_bloqueado and turno == 1:
             aviso = font_small.render("Turno J1...", True, BLANCO)
             screen.blit(aviso, (ANCHO//2-50, ALTO-100))

    elif estado == RESULTADO:
        screen.fill(NEGRO)
        t = font_big.render(resultado_texto, True, DORADO)
        s1 = font_small.render(f"P1 Total: {total[1]}", True, AZUL_J1)
        n2 = "IA" if modo == "CPU" else "P2"
        col2 = ROJO_IA if modo == "CPU" else BLANCO
        s2 = font_small.render(f"{n2} Total: {total[2]}", True, col2)
        screen.blit(t, (ANCHO//2 - t.get_width()//2, 300))
        screen.blit(s1, (ANCHO//2 - 100, 450))
        screen.blit(s2, (ANCHO//2 - 100, 500))
        if pygame.time.get_ticks() - timer_transicion > 2500:
            idx_mapa += 1
            if idx_mapa >= len(mapas): estado = FINAL
            else: 
                turno = 1; golpes = {1:0, 2:0}; cargar_nivel()
                estado = JUGANDO; pygame.event.clear(); turn_cooldown = pygame.time.get_ticks()

    elif estado == FINAL:
        screen.fill(NEGRO)
        w = "¡EMPATE!"; c = BLANCO
        if total[1] < total[2]: w = "¡VICTORIA JUGADOR 1!"; c = AZUL_J1
        elif total[2] < total[1]: 
            n = "LA IA" if modo=="CPU" else "JUGADOR 2"
            w = f"¡VICTORIA {n}!"; c = ROJO_IA
        tw = font_big.render(w, True, c)
        ts = font_small.render(f"Final Score: {total[1]} - {total[2]}", True, BLANCO)
        te = font_small.render("ESC para Salir", True, GRIS)
        screen.blit(tw, (ANCHO//2 - tw.get_width()//2, 300))
        screen.blit(ts, (ANCHO//2 - ts.get_width()//2, 500))
        screen.blit(te, (ANCHO//2 - te.get_width()//2, 600))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()