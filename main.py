import pygame
import math
import sys
import random

# Initial configuration
WIDTH, HEIGHT = 1100, 800
FPS = 60
BG_COLOR = (250, 250, 255) # Light Mode
UI_SIDEBAR = (235, 235, 245)
UI_TEXT = (40, 40, 60)
UI_ACCENT = (100, 100, 255)

# High-contrast colors for White Theme
DIM_COLORS = {
    1: (150, 150, 150),
    2: (0, 180, 80),
    3: (0, 120, 255),
    4: (220, 20, 120),
    5: (180, 160, 0),
    6: (255, 100, 0),
    7: (100, 40, 200)
}

class DimensionSim:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption("N-Dimensional Hypercube - Light Mode & Morphing")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Inter", 18, bold=True)
        self.large_font = pygame.font.SysFont("Inter", 40, bold=True)
        
        self.current_dim = 4
        self.points = []
        self.rotation_planes = []
        self.generate_points()
        
        self.auto_rotate = False
        self.glow_effect = True
        self.is_dragging = False
        self.is_panning = False
        self.dragged_vertex = None # To move individual points
        
        self.last_mouse_pos = (0, 0)
        self.scale = 320
        self.offset_x, self.offset_y = (WIDTH // 2 + 100), (HEIGHT // 2)
        
        # UI
        self.ui_buttons = []
        for i in range(1, 8):
            self.ui_buttons.append({'dim': i, 'rect': pygame.Rect(30, 120 + (i-1)*55, 120, 45)})
        
        self.hovered_node = None
        self.bloom_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    def generate_points(self):
        self.points = []
        for i in range(2**self.current_dim):
            point = []
            for j in range(self.current_dim):
                point.append(1.0 if (i >> j) & 1 else -1.0)
            self.points.append(point)
            
        self.rotation_planes = []
        for i in range(self.current_dim):
            for j in range(i + 1, self.current_dim):
                speed = random.uniform(0.005, 0.012)
                self.rotation_planes.append({
                    'axes': (i, j),
                    'angle': 0.0 if i < 2 and j < 2 else random.uniform(0, math.tau),
                    'speed': speed if random.random() > 0.5 else -speed
                })

    def rotate_point(self, point, axis1, axis2, angle):
        if axis1 >= len(point) or axis2 >= len(point): return point
        ca, sa = math.cos(angle), math.sin(angle)
        x, y = point[axis1], point[axis2]
        new_p = list(point)
        new_p[axis1] = x * ca - y * sa
        new_p[axis2] = x * sa + y * ca
        return new_p

    def project_point(self, point, dim):
        factor = 2.8
        if dim <= 2: return point
        z = point[dim-1]
        w = 1 / (max(0.1, factor - z)) # Safety
        return [p * w for p in point[:dim-1]]

    def run(self):
        running = True
        while running:
            self.screen.fill(BG_COLOR)
            m_pos = pygame.mouse.get_pos()
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                if event.type == pygame.MOUSEWHEEL:
                    self.scale = max(20, min(5000, self.scale + event.y * (self.scale * 0.1)))

                if event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1: # Left Click
                        clicked_ui = False
                        for btn in self.ui_buttons:
                            if btn['rect'].collidepoint(event.pos):
                                self.current_dim = btn['dim']
                                self.generate_points()
                                clicked_ui = True
                                break
                        
                        if not clicked_ui:
                            if self.hovered_node is not None:
                                self.dragged_vertex = self.hovered_node
                            else:
                                self.is_dragging = True
                    elif event.button == 3: # Right Click for panning
                        self.is_panning = True
                    self.last_mouse_pos = event.pos
                
                if event.type == pygame.MOUSEBUTTONUP:
                    if event.button == 1:
                        self.is_dragging = False
                        self.dragged_vertex = None
                    if event.button == 3:
                        self.is_panning = False
                
                if event.type == pygame.MOUSEMOTION:
                    dx, dy = event.pos[0] - self.last_mouse_pos[0], event.pos[1] - self.last_mouse_pos[1]
                    
                    if self.dragged_vertex is not None:
                        # "Really Move" - Shift raw values scaled by zoom
                        self.points[self.dragged_vertex][0] += dx / self.scale
                        if len(self.points[self.dragged_vertex]) > 1:
                            self.points[self.dragged_vertex][1] += dy / self.scale
                    elif self.is_dragging:
                        if len(self.rotation_planes) >= 1:
                            self.rotation_planes[0]['angle'] += dx * 0.008
                        if len(self.rotation_planes) >= 2:
                            self.rotation_planes[1]['angle'] += dy * 0.008
                    elif self.is_panning:
                        self.offset_x += dx
                        self.offset_y += dy
                    self.last_mouse_pos = event.pos

                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE: self.auto_rotate = not self.auto_rotate
                    if event.key == pygame.K_g: self.glow_effect = not self.glow_effect
                    if event.key == pygame.K_r: self.generate_points() # Reset morphing

            # 1. Rotations
            if self.auto_rotate:
                for plane in self.rotation_planes:
                    plane['angle'] += plane['speed']

            # 2. Projection & Interaction
            projected_2d = []
            self.hovered_node = None
            for idx, p in enumerate(self.points):
                curr_p = list(p)
                for plane in self.rotation_planes:
                    curr_p = self.rotate_point(curr_p, *plane['axes'], plane['angle'])
                for d in range(self.current_dim, 2, -1):
                    curr_p = self.project_point(curr_p, d)
                
                x = curr_p[0] * self.scale + self.offset_x
                y = curr_p[1] * self.scale + self.offset_y if len(curr_p) > 1 else self.offset_y
                projected_2d.append((x, y))
                
                if math.hypot(x - m_pos[0], y - m_pos[1]) < 12:
                    self.hovered_node = idx

            # 3. Render
            c = DIM_COLORS[self.current_dim]
            if self.glow_effect:
                self.bloom_surface.fill((0,0,0,0))
                for i in range(len(projected_2d)):
                    for j in range(i + 1, len(projected_2d)):
                        diff = i ^ j
                        if diff > 0 and (diff & (diff-1)) == 0 and int(math.log2(diff)) < self.current_dim:
                            pygame.draw.line(self.bloom_surface, (*c, 40), projected_2d[i], projected_2d[j], 10)
                self.screen.blit(self.bloom_surface, (0, 0))

            for i in range(len(projected_2d)):
                for j in range(i + 1, len(projected_2d)):
                    diff = i ^ j
                    if diff > 0 and (diff & (diff-1)) == 0 and int(math.log2(diff)) < self.current_dim:
                        pygame.draw.line(self.screen, c, projected_2d[i], projected_2d[j], 2)

            # Nodes
            for idx, p in enumerate(projected_2d):
                node_color = (0,0,0) if self.hovered_node == idx else (100, 100, 120)
                outline = (255, 255, 255)
                size = 6 if self.hovered_node == idx else 4
                if self.hovered_node == idx:
                    pygame.draw.circle(self.screen, c + (100,), (int(p[0]), int(p[1])), size + 5, 2)
                pygame.draw.circle(self.screen, node_color, (int(p[0]), int(p[1])), size)

            self.draw_ui()
            pygame.display.flip()
            self.clock.tick(FPS)
        pygame.quit()

    def draw_ui(self):
        pygame.draw.rect(self.screen, UI_SIDEBAR, (0, 0, 200, HEIGHT))
        pygame.draw.line(self.screen, (200,200,225), (200, 0), (200, HEIGHT), 1)
        
        title = self.large_font.render(f"{self.current_dim}D", True, DIM_COLORS[self.current_dim])
        self.screen.blit(title, (30, 30))
        
        info = self.font.render("N-Dim Manipulator", True, UI_TEXT)
        self.screen.blit(info, (30, 75))
        
        for btn in self.ui_buttons:
            is_active = btn['dim'] == self.current_dim
            color = DIM_COLORS[btn['dim']] if is_active else (210, 210, 225)
            pygame.draw.rect(self.screen, color, btn['rect'], border_radius=8)
            if is_active:
                pygame.draw.rect(self.screen, (0, 0, 0), btn['rect'], 2, border_radius=8)
            
            label = self.font.render(f"Dim {btn['dim']}", True, (255,255,255) if is_active else (80,80,100))
            label_rect = label.get_rect(center=btn['rect'].center)
            self.screen.blit(label, label_rect)

        help_text = [
            "Drag Node: Morph",
            "Right-Click: Pan",
            "Scroll: Zoom",
            "R Key: Reset",
            "G Key: Glow"
        ]
        for i, text in enumerate(help_text):
            t = self.font.render(text, True, (120, 120, 150))
            self.screen.blit(t, (20, HEIGHT - 140 + i*25))

if __name__ == "__main__":
    sim = DimensionSim()
    sim.run()


if __name__ == "__main__":
    sim = DimensionSim()
    sim.run()
