import pygame
import math
import sys
import random

pygame.init()
WIDTH, HEIGHT = 700, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Bouncing Ball Chaos")
clock = pygame.time.Clock()

# Colors - Vibrant neon palette
BG = (10, 10, 18)
CIRCLE_COLOR = (60, 60, 80)
VENT_GLOW = (0, 255, 180)

# Ball color palette - gradient from warm to cool
BALL_COLORS = [
    (255, 94, 98),    # Coral red
    (255, 154, 86),   # Orange
    (255, 206, 86),   # Yellow
    (129, 236, 144),  # Lime green
    (72, 219, 251),   # Cyan
    (156, 136, 255),  # Purple
    (255, 107, 214),  # Pink
    (255, 255, 255),  # White spark
]

CENTER = (WIDTH // 2, HEIGHT // 2)
RADIUS = 200
VENT_ANGLE = math.radians(40)  # Size of the open vent

circle_angle = 0
rotation_speed = 0.015

balls = []
escaped_balls = []  # Balls that escaped through the vent
score = 0
spawn_timer = 0

font = pygame.font.Font(None, 36)
title_font = pygame.font.Font(None, 28)


class Ball:
    def __init__(self, x=None, y=None, vx=None, vy=None, color=None, generation=0):
        if x is None:
            # Spawn at center with random velocity
            self.x, self.y = CENTER
            angle = random.uniform(0, 2 * math.pi)
            speed = 6  # Consistent speed for all balls (increased)
            self.vx = math.cos(angle) * speed
            self.vy = math.sin(angle) * speed
        else:
            self.x, self.y = x, y
            self.vx = vx if vx else random.uniform(-4, 4)
            self.vy = vy if vy else random.uniform(-4, 4)
        
        self.radius = max(4, 8 - generation)  # Smaller balls for later generations
        self.generation = generation
        self.color = color if color else random.choice(BALL_COLORS)
        self.trail = []
        self.max_trail = 12
        self.glow_phase = random.uniform(0, math.pi * 2)
        self.alive = True

    def update(self):
        # Store trail positions
        self.trail.append((self.x, self.y))
        if len(self.trail) > self.max_trail:
            self.trail.pop(0)
        
        # Apply movement
        self.x += self.vx
        self.y += self.vy
        
        # Apply slight gravity toward center for interesting motion
        dx = CENTER[0] - self.x
        dy = CENTER[1] - self.y
        dist = math.hypot(dx, dy)
        if dist > 0:
            self.vx += dx / dist * 0.05
            self.vy += dy / dist * 0.05
        
        # Glow animation
        self.glow_phase += 0.15

    def check_boundary_collision(self, vent_start_angle, vent_end_angle):
        """Check collision with rotating circle boundary"""
        dx = self.x - CENTER[0]
        dy = self.y - CENTER[1]
        dist = math.hypot(dx, dy)
        
        if dist >= RADIUS - self.radius:
            # Calculate ball's angle relative to center
            ball_angle = math.atan2(dy, dx)
            if ball_angle < 0:
                ball_angle += 2 * math.pi
            
            # Normalize vent angles
            vs = vent_start_angle % (2 * math.pi)
            ve = vent_end_angle % (2 * math.pi)
            
            # Check if ball is in vent opening
            in_vent = False
            if vs < ve:
                in_vent = vs <= ball_angle <= ve
            else:
                in_vent = ball_angle >= vs or ball_angle <= ve
            
            if in_vent and dist >= RADIUS - self.radius:
                # Ball escapes through vent!
                return "escaped"
            elif not in_vent:
                # Bounce off the wall
                # Normal vector pointing inward
                nx = -dx / dist
                ny = -dy / dist
                
                # Reflect velocity
                dot = self.vx * nx + self.vy * ny
                self.vx -= 2 * dot * nx
                self.vy -= 2 * dot * ny
                
                # Normalize speed to ensure consistent velocity
                current_speed = math.hypot(self.vx, self.vy)
                if current_speed > 0:
                    self.vx = (self.vx / current_speed) * 6
                    self.vy = (self.vy / current_speed) * 6
                
                # Move ball inside boundary
                self.x = CENTER[0] + (RADIUS - self.radius - 2) * (dx / dist)
                self.y = CENTER[1] + (RADIUS - self.radius - 2) * (dy / dist)
                
                return "bounced"
        
        return None

    def draw(self):
        # Draw trail with fading effect
        for i, pos in enumerate(self.trail):
            alpha = i / len(self.trail)
            trail_radius = int(self.radius * alpha * 0.6)
            if trail_radius > 0:
                trail_color = tuple(int(c * alpha * 0.4) for c in self.color)
                pygame.draw.circle(screen, trail_color, (int(pos[0]), int(pos[1])), trail_radius)
        
        # Draw glow
        glow_intensity = (math.sin(self.glow_phase) + 1) * 0.3 + 0.4
        glow_radius = int(self.radius * 2.5)
        glow_surface = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
        glow_color = (*self.color[:3], int(60 * glow_intensity))
        pygame.draw.circle(glow_surface, glow_color, (glow_radius, glow_radius), glow_radius)
        screen.blit(glow_surface, (int(self.x) - glow_radius, int(self.y) - glow_radius))
        
        # Draw main ball
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        
        # Draw highlight
        highlight_pos = (int(self.x - self.radius * 0.3), int(self.y - self.radius * 0.3))
        pygame.draw.circle(screen, (255, 255, 255), highlight_pos, max(1, self.radius // 3))


class EscapedBall:
    """Ball that has escaped through the vent and flies away"""
    def __init__(self, x, y, vx, vy, color):
        self.x, self.y = x, y
        self.vx = vx * 1.5
        self.vy = vy * 1.5
        self.color = color
        self.radius = 6
        self.alpha = 255
        self.trail = []
        
    def update(self):
        self.trail.append((self.x, self.y, self.alpha))
        if len(self.trail) > 20:
            self.trail.pop(0)
        
        self.x += self.vx
        self.y += self.vy
        self.alpha -= 4
        
    def draw(self):
        # Draw trail
        for pos in self.trail:
            alpha = pos[2] / 255 * 0.3
            if alpha > 0:
                color = tuple(int(c * alpha) for c in self.color)
                pygame.draw.circle(screen, color, (int(pos[0]), int(pos[1])), 3)
        
        if self.alpha > 0:
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)


def draw_rotating_circle(vent_start, vent_end):
    """Draw the circle with the rotating vent opening"""
    # Draw arc segments (everything except the vent)
    num_segments = 60
    segment_angle = (2 * math.pi) / num_segments
    
    for i in range(num_segments):
        start = i * segment_angle
        end = (i + 1) * segment_angle
        mid = (start + end) / 2
        
        # Check if this segment is in the vent
        vs = vent_start % (2 * math.pi)
        ve = vent_end % (2 * math.pi)
        
        in_vent = False
        if vs < ve:
            in_vent = vs <= mid <= ve
        else:
            in_vent = mid >= vs or mid <= ve
        
        if not in_vent:
            # Draw segment
            p1 = (CENTER[0] + RADIUS * math.cos(start), CENTER[1] + RADIUS * math.sin(start))
            p2 = (CENTER[0] + RADIUS * math.cos(end), CENTER[1] + RADIUS * math.sin(end))
            
            # Color gradient based on position
            hue_shift = (i / num_segments) * 0.3
            color = (
                int(40 + 40 * math.sin(circle_angle + i * 0.1)),
                int(50 + 30 * math.cos(circle_angle + i * 0.15)),
                int(80 + 40 * math.sin(circle_angle + i * 0.2))
            )
            pygame.draw.line(screen, color, p1, p2, 3)
    
    # Draw vent edges with glow
    vent_p1 = (CENTER[0] + RADIUS * math.cos(vent_start), CENTER[1] + RADIUS * math.sin(vent_start))
    vent_p2 = (CENTER[0] + RADIUS * math.cos(vent_end), CENTER[1] + RADIUS * math.sin(vent_end))
    
    # Glow effect at vent edges
    glow_pulse = (math.sin(pygame.time.get_ticks() / 200) + 1) * 0.5
    glow_color = (
        int(VENT_GLOW[0] * glow_pulse),
        int(VENT_GLOW[1] * glow_pulse),
        int(VENT_GLOW[2] * glow_pulse)
    )
    
    pygame.draw.circle(screen, glow_color, (int(vent_p1[0]), int(vent_p1[1])), 8)
    pygame.draw.circle(screen, glow_color, (int(vent_p2[0]), int(vent_p2[1])), 8)
    pygame.draw.circle(screen, VENT_GLOW, (int(vent_p1[0]), int(vent_p1[1])), 4)
    pygame.draw.circle(screen, VENT_GLOW, (int(vent_p2[0]), int(vent_p2[1])), 4)


def spawn_new_balls(parent_ball):
    """Spawn 3 new balls from center when parent hits the wall"""
    new_balls = []
    speed = 7  # Consistent speed for all balls
    
    # Random starting angle for variety
    start_angle = random.uniform(0, 2 * math.pi)
    
    for i in range(3):
        # 3 balls evenly distributed (120 degrees apart)
        angle = start_angle + (i * 2 * math.pi / 3)  # 0, 120, 240 degrees
        
        vx = math.cos(angle) * speed
        vy = math.sin(angle) * speed
        
        # Pick a color close to parent's color in the palette
        parent_idx = BALL_COLORS.index(parent_ball.color) if parent_ball.color in BALL_COLORS else 0
        color_offset = random.randint(-1, 1)
        new_color_idx = (parent_idx + color_offset) % len(BALL_COLORS)
        
        new_ball = Ball(
            x=CENTER[0],  # Spawn from center
            y=CENTER[1],  # Spawn from center
            vx=vx,
            vy=vy,
            color=BALL_COLORS[new_color_idx],
            generation=parent_ball.generation + 1
        )
        new_balls.append(new_ball)

    
    return new_balls


def draw_ui():
    # Score display
    score_text = font.render(f"Escaped: {score}", True, VENT_GLOW)
    screen.blit(score_text, (WIDTH // 2 - score_text.get_width() // 2, 30))
    
    # Ball count
    count_text = title_font.render(f"Balls: {len(balls)}", True, (100, 100, 120))
    screen.blit(count_text, (WIDTH // 2 - count_text.get_width() // 2, 60))
    
    # Instructions
    if len(balls) == 0:
        inst_text = title_font.render("Click to spawn a ball!", True, (80, 80, 100))
        screen.blit(inst_text, (WIDTH // 2 - inst_text.get_width() // 2, HEIGHT - 50))


# Spawn initial ball
balls.append(Ball())

running = True
while running:
    screen.fill(BG)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                # Clear all balls and reset
                balls.clear()
                escaped_balls.clear()
                balls.append(Ball())
            if event.key == pygame.K_UP:
                rotation_speed += 0.005
            if event.key == pygame.K_DOWN:
                rotation_speed = max(0.005, rotation_speed - 0.005)

    # Update circle rotation
    circle_angle += rotation_speed
    
    # Calculate vent position (rotates with circle)
    vent_start = circle_angle - VENT_ANGLE / 2
    vent_end = circle_angle + VENT_ANGLE / 2

    # Draw the rotating circle
    draw_rotating_circle(vent_start, vent_end)

    # Update and draw balls
    new_balls_to_add = []
    
    for ball in balls[:]:
        ball.update()
        
        # Check boundary collision
        result = ball.check_boundary_collision(vent_start, vent_end)
        
        if result == "escaped":
            # Ball escaped through vent!
            escaped_balls.append(EscapedBall(ball.x, ball.y, ball.vx, ball.vy, ball.color))
            balls.remove(ball)
            score += 1
        elif result == "bounced":
            # Spawn 3 new balls! (limit to prevent too many)
            if len(balls) + len(new_balls_to_add) < 200:
                new_balls_to_add.extend(spawn_new_balls(ball))
        
        if ball in balls:
            ball.draw()
    
    # Add new spawned balls
    balls.extend(new_balls_to_add)
    
    # Update and draw escaped balls
    for eb in escaped_balls[:]:
        eb.update()
        eb.draw()
        if eb.alpha <= 0:
            escaped_balls.remove(eb)

    draw_ui()

    pygame.display.flip()
    clock.tick(60)
