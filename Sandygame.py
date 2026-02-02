import pygame
import random
import math

pygame.init()

# --- 1. HARDCODED COLOR DEFINITIONS (No more Name Errors) ---
CYAN    = (0, 255, 255)
MAGENTA = (255, 0, 255)
YELLOW  = (255, 255, 0)
WHITE   = (255, 255, 255)
RED     = (255, 0, 50)
NAVY    = (5, 5, 20)
GRAY    = (40, 40, 60)
L_GRAY  = (100, 100, 150)

# --- 2. CONFIGURATION ---
WIDTH, HEIGHT = 1100, 650
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

GRAVITY = 0.8
WORLD_TIME_SCALE = 1.0 
LAUNCH_FORCE = 85

# Player
player = pygame.Rect(200, 460, 45, 70)
player_vel = [0, 0]
on_ground = True
was_in_air = False

# Combat Systems
is_sandy_active = False
sandy_timer = 0
sandy_cooldown = 0
held_enemies = [] 
grapple_active = False
throw_charge_timer = 0
psychosis_level = 0

# Visuals
after_images = []
blood_particles = []
shockwaves = [] 
camera_x = 0
shake = 0
floor_glow = 0

# --- 3. BUILDING & ENEMY GENERATORS ---
buildings = []
enemies = []

def create_city():
    global buildings, enemies, blood_particles, shockwaves
    buildings = []
    enemies = []
    blood_particles = []
    shockwaves = []
    for i in range(12):
        blocks = []
        x_pos = 1500 + i * 900
        for r in range(8):
            for c in range(3):
                rect = pygame.Rect(x_pos + (c * 40), 530 - (r + 1) * 40, 38, 38)
                blocks.append({'rect': rect, 'vx': 0, 'vy': 0, 'broken': False, 'is_heavy': (r == 7)})
        buildings.append(blocks)
    
    for _ in range(10):
        enemies.append({'rect': pygame.Rect(random.randint(800, 3000), 470, 40, 50), 
                        'vx': 0, 'vy': 0, 'is_hit': False, 'held': False})

create_city()

def spawn_blood(x, y, vx, vy, count=10):
    for _ in range(count):
        blood_particles.append({'x': x, 'y': y, 'vx': vx*0.1 + random.uniform(-5,5), 
                                'vy': vy*0.1 + random.uniform(-8,0), 'life': 255})

# --- 4. MAIN LOOP ---
running = True
while running:
    clock.tick(60)
    screen.fill(NAVY) # Using the defined NAVY tuple
    mouse_pos = pygame.mouse.get_pos()
    mouse_btns = pygame.mouse.get_pressed()

    for event in pygame.event.get():
        if event.type == pygame.QUIT: running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r: create_city() # RESET BUTTON

    keys = pygame.key.get_pressed()

    # Sandevistan Toggle
    if keys[pygame.K_LSHIFT] and sandy_cooldown <= 0:
        is_sandy_active = True; sandy_timer = 65; sandy_cooldown = 200; WORLD_TIME_SCALE = 0.15
    
    # Movement
    move_speed = 11 if not is_sandy_active else 32
    if keys[pygame.K_a]: player_vel[0] = -move_speed
    elif keys[pygame.K_d]: player_vel[0] = move_speed
    else: player_vel[0] *= 0.85

    if keys[pygame.K_SPACE] and on_ground:
        player_vel[1] = -18; on_ground = False

    if is_sandy_active:
        sandy_timer -= 1
        after_images.append([player.copy(), 150, CYAN])
        if sandy_timer <= 0: is_sandy_active = False; WORLD_TIME_SCALE = 1.0
    if sandy_cooldown > 0: sandy_cooldown -= 1

    # Grapple & Throw
    if mouse_btns[2]: 
        grapple_active = True
        for e in enemies:
            rel_x = e['rect'].centerx - camera_x
            if math.hypot(rel_x - mouse_pos[0], e['rect'].centery - mouse_pos[1]) < 220:
                if not e['held'] and len(held_enemies) < 5:
                    e['held'] = True; held_enemies.append(e)
        for i, e in enumerate(held_enemies):
            t_x = player.centerx + math.cos(pygame.time.get_ticks()*0.01 + i) * 85
            t_y = player.centery + math.sin(pygame.time.get_ticks()*0.01 + i) * 85
            e['rect'].centerx += (t_x - e['rect'].centerx) * 0.2
            e['rect'].centery += (t_y - e['rect'].centery) * 0.2
        throw_charge_timer += 1
        if throw_charge_timer == 25 and on_ground: player_vel[1] = -19; on_ground = False
    else:
        if held_enemies:
            shake = 40
            for e in held_enemies:
                e['held'] = False; e['is_hit'] = True
                dx, dy = (mouse_pos[0] + camera_x) - e['rect'].centerx, mouse_pos[1] - e['rect'].centery
                angle = math.atan2(dy, dx)
                e['vx'], e['vy'] = math.cos(angle) * LAUNCH_FORCE, math.sin(angle) * LAUNCH_FORCE
            held_enemies = []
        grapple_active = False; throw_charge_timer = 0

    # Player Physics
    if not on_ground: was_in_air = True
    player_vel[1] += GRAVITY
    player.x += player_vel[0]
    player.y += player_vel[1]
    if player.y >= 460:
        if was_in_air and player_vel[1] > 5:
            shockwaves.append([player.centerx, 530, 10, 255]); floor_glow = 255; shake = 25
        player.y = 460; player_vel[1] = 0; on_ground = True; was_in_air = False

    # Damage & Destruction
    hit_box = player.inflate(50, 30)
    for e in enemies[:]:
        if not e['is_hit'] and not e['held']:
            if (is_sandy_active and hit_box.colliderect(e['rect'])) or (floor_glow > 200 and abs(e['rect'].centerx-player.centerx) < 220):
                e['is_hit'] = True; e['vy'] = -15; e['vx'] = player_vel[0]*2.2; psychosis_level += 5
                spawn_blood(e['rect'].centerx, e['rect'].centery, e['vx'], -10)
        if e['is_hit'] and not e['held']:
            e['rect'].x += e['vx'] * WORLD_TIME_SCALE
            e['rect'].y += e['vy'] * WORLD_TIME_SCALE
            e['vy'] += GRAVITY * WORLD_TIME_SCALE
            if e['rect'].y > 480: e['rect'].y = 480; e['vy'] *= -0.3

    for b_list in buildings:
        for block in b_list:
            if not block['broken']:
                impacts = [en for en in enemies if en['is_hit']]
                if is_sandy_active: impacts.append({'rect': hit_box, 'vx': player_vel[0], 'vy': player_vel[1]})
                for src in impacts:
                    if block['rect'].colliderect(src['rect']):
                        block['broken'] = True; block['vx'], block['vy'] = src['vx']*0.4, -5; psychosis_level += 2
            else:
                block['rect'].x += block['vx'] * WORLD_TIME_SCALE
                block['rect'].y += block['vy'] * WORLD_TIME_SCALE
                block['vy'] += GRAVITY * WORLD_TIME_SCALE
                if block['rect'].y > 530: block['rect'].y = 530; block['vx'] *= 0.9
                if block['vy'] > 2:
                    for e in enemies:
                        if not e['is_hit'] and block['rect'].colliderect(e['rect']):
                            e['is_hit'] = True; e['vy'] = -10; e['vx'] = block['vx'] * 1.5; spawn_blood(e['rect'].centerx, e['rect'].centery, e['vx'], -5)

    # Rendering
    camera_x += (player.x - camera_x - WIDTH//2) * 0.1
    if psychosis_level > 50 and random.random() > 0.96: screen.fill(WHITE)
    psychosis_level = max(0, psychosis_level - 0.4)
    off_x = random.randint(-shake, shake) if shake > 0 else 0
    if shake > 0: shake -= 1

    f_c = CYAN if floor_glow <= 0 else (floor_glow, 255-floor_glow, 255-floor_glow)
    if floor_glow > 0: floor_glow -= 8
    pygame.draw.line(screen, f_c, (0, 530), (WIDTH, 530), 4)

    for s in shockwaves[:]:
        s[2] += 15; s[3] -= 10
        if s[3] <= 0: shockwaves.remove(s)
        else:
            r = pygame.Rect(0, 0, s[2] * 2, 30); r.center = (s[0] - camera_x + off_x, s[1])
            pygame.draw.ellipse(screen, f_c, r, 2)

    for b_list in buildings:
        for block in b_list:
            color = GRAY if not block['broken'] else MAGENTA
            if block['is_heavy'] and not block['broken']: color = L_GRAY
            pygame.draw.rect(screen, color, block['rect'].move(-camera_x + off_x, 0))

    for p in blood_particles[:]:
        p['x'] += p['vx']*WORLD_TIME_SCALE; p['y'] += p['vy']*WORLD_TIME_SCALE; p['life'] -= 5
        if p['life'] > 0: pygame.draw.rect(screen, RED, (p['x']-camera_x+off_x, p['y'], 4, 4))
        else: blood_particles.remove(p)

    for img in after_images[:]:
        s_i = pygame.Surface((45, 70)); s_i.set_alpha(img[1]); s_i.fill(img[2])
        screen.blit(s_i, (img[0].x - camera_x + off_x, img[0].y)); img[1] -= 15
        if img[1] <= 0: after_images.remove(img)

    for e in enemies:
        c = (0, 255, 150) if not e['is_hit'] else RED
        if e['held']: c = WHITE
        pygame.draw.rect(screen, c, e['rect'].move(-camera_x + off_x, 0))

    pygame.draw.rect(screen, YELLOW if is_sandy_active else CYAN, player.move(-camera_x + off_x, 0))
    pygame.display.flip()

pygame.quit()