import pygame
import math
import random
import time
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *

# Constants
PLAYER_SPEED = 0.1
MOUSE_SENSITIVITY = 0.1
PLAYER_HEIGHT = 1.5
CELL_SIZE = 2.0
WALL_HEIGHT = 3.0
MAZE_WIDTH = 15
MAZE_HEIGHT = 15
PLAYER_RADIUS = 0.25
MIN_WALL_DISTANCE = 0.02  # Minimum distance from wall to prevent clipping

# Special cell types
CELL_NORMAL = 0
CELL_SLOW = 1      # Slow zone
CELL_RESET = 2     # Reset to start
CELL_ROTATE = 3    # Rotate 90 degrees
CELL_SPEED = 4     # Speed boost
CELL_LAUNCH = 5    # Launch above walls
CELL_HINT = 6      # Path hint

class Player:
    def __init__(self):
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0
        self.yaw = 0.0
        self.pitch = 0.0
        self.speed_multiplier = 1.0
        self.launched = False
        self.launch_height = 0.0
        self.launch_time = 0.0

class FirstPersonGame:
    def __init__(self):
        pygame.init()
        
        self.width = 1200
        self.height = 800
        self.screen = pygame.display.set_mode((self.width, self.height), DOUBLEBUF | OPENGL)
        pygame.display.set_caption("Maze Game")
        pygame.mouse.set_visible(False)
        pygame.event.set_grab(True)
        
        # Initialize OpenGL
        glEnable(GL_DEPTH_TEST)
        glClearColor(0.0, 0.0, 0.0, 1.0)  # Black sky/background
        
        # Enable OpenGL lighting
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)  # Flashlight
        glEnable(GL_LIGHT1)  # Moonlight
        
        # Set flashlight color (white light)
        glLightfv(GL_LIGHT0, GL_DIFFUSE, [1.0, 1.0, 1.0, 1.0])
        glLightfv(GL_LIGHT0, GL_SPECULAR, [1.0, 1.0, 1.0, 1.0])
        
        # Set spotlight settings
        glLightf(GL_LIGHT0, GL_SPOT_CUTOFF, 60.0)  # Wider 60 degree cone angle for larger visible area
        glLightf(GL_LIGHT0, GL_SPOT_EXPONENT, 1.5)  # Softer falloff for wider coverage
        
        # Set attenuation (distance falloff) - reduced for longer reach
        glLightf(GL_LIGHT0, GL_CONSTANT_ATTENUATION, 1.0)
        glLightf(GL_LIGHT0, GL_LINEAR_ATTENUATION, 0.05)  # Reduced for longer reach
        glLightf(GL_LIGHT0, GL_QUADRATIC_ATTENUATION, 0.02)  # Reduced for longer reach
        
        # Set up moonlight (directional light from above)
        glLightfv(GL_LIGHT1, GL_DIFFUSE, [0.3, 0.3, 0.35, 1.0])  # Soft blue-white moonlight
        glLightfv(GL_LIGHT1, GL_SPECULAR, [0.2, 0.2, 0.25, 1.0])
        glLightf(GL_LIGHT1, GL_CONSTANT_ATTENUATION, 1.0)
        glLightf(GL_LIGHT1, GL_LINEAR_ATTENUATION, 0.0)
        glLightf(GL_LIGHT1, GL_QUADRATIC_ATTENUATION, 0.0)
        
        # Set global ambient to very low so the world is dark when not lit
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, [0.05, 0.05, 0.05, 1.0])
        
        # Enable color material so colors show properly
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        
        # Set material properties for better lighting response
        glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, [1.0, 1.0, 1.0, 1.0])
        glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, 50.0)
        
        # Set up projection matrix
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(70, self.width / self.height, 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW)
        
        # Generate maze (1 = wall, 0 = path)
        self.maze = self.generate_maze()
        
        # Initialize player at start position (center of starting cell)
        self.player = Player()
        # Start in the center of cell (1, 1) which should always be a path
        self.start_x = 1.0 * CELL_SIZE + CELL_SIZE / 2
        self.start_z = 1.0 * CELL_SIZE + CELL_SIZE / 2
        self.player.x = self.start_x
        self.player.z = self.start_z
        
        # Exit position (bottom-right corner)
        self.exit_x = MAZE_WIDTH - 2
        self.exit_z = MAZE_HEIGHT - 2
        
        # Game state
        self.won = False
        self.finish_time = 0
        
        # Special cells: dict mapping (x, z) -> cell_type
        self.special_cells = {}
        self.place_specials()
        
        # Hint system
        self.hint_charges = 3
        self.hint_cooldown_end = 0.0  # Time when cooldown ends
        self.hint_cooldown_duration = 5.0  # 5 seconds cooldown
        self.hint_display_duration = 10.0  # Show hint for 10 seconds
        self.hint_start_time = 0.0
        self.showing_hint = False
        self.hint_path = []
        
        # Track last cell to detect cell changes
        self.last_cell = (-1, -1)
        
        # Rotate trap cooldown
        self.rotate_cooldown_end = 0.0  # Time when rotate cooldown ends
        self.rotate_cooldown_duration = 2.0  # 2 seconds cooldown between rotations
        
        # Speed effect timing
        self.speed_effect_active = False
        self.speed_effect_type = None  # 'speed' or 'slow'
        self.speed_effect_end_time = 0.0
        self.speed_effect_duration = 2.0  # 2 seconds for speed boost
        self.slow_effect_duration = 6.0  # 6 seconds for slow zone
        
        # Legend menu state
        self.show_legend = False
        
        # Visual feedback messages
        self.feedback_messages = []  # List of (message, color, end_time) tuples
        self.feedback_duration = 2.0  # Show messages for 2 seconds
        
        # Statistics tracking
        self.cells_visited = set()
        self.distance_traveled = 0.0
        self.last_x = self.player.x
        self.last_z = self.player.z
        
        # Time tracking
        self.start_time = pygame.time.get_ticks()
        
        # Initialize font for text rendering
        pygame.font.init()
        self.font = pygame.font.Font(None, 36)
        # Try to get a bold system font, fallback to larger default font
        try:
            self.large_font = pygame.font.SysFont("arial", 72, bold=True)
        except:
            self.large_font = pygame.font.Font(None, 72)  # Larger font for launch status
        
        # Load textures (will try textures/ subfolder first, then current directory)
        self.wall_texture = self.load_texture("brick_project.png")
        self.floor_texture = self.load_texture("floor_texture.png")
        self.ceiling_texture = self.load_texture("ceiling_texture.png")
    
    def generate_maze(self):
        """Generate a simple maze pattern using recursive backtracking"""
        # Start with all walls
        maze = [[1 for _ in range(MAZE_WIDTH)] for _ in range(MAZE_HEIGHT)]
        
        # Generate maze using recursive backtracking
        stack = []
        start_x, start_z = 1, 1
        maze[start_z][start_x] = 0
        stack.append((start_x, start_z))
        
        directions = [(0, 2), (2, 0), (0, -2), (-2, 0)]
        
        while stack:
            current_x, current_z = stack[-1]
            neighbors = []
            
            for dx, dz in directions:
                nx, nz = current_x + dx, current_z + dz
                if (0 < nx < MAZE_WIDTH - 1 and 0 < nz < MAZE_HEIGHT - 1 and 
                    maze[nz][nx] == 1):
                    neighbors.append((nx, nz, current_x + dx//2, current_z + dz//2))
            
            if neighbors:
                nx, nz, wall_x, wall_z = random.choice(neighbors)
                maze[nz][nx] = 0
                maze[wall_z][wall_x] = 0
                stack.append((nx, nz))
            else:
                stack.pop()
        
        # Ensure start and end are open
        maze[1][1] = 0
        maze[MAZE_HEIGHT - 2][MAZE_WIDTH - 2] = 0
        
        # Create outer boundary walls
        for x in range(MAZE_WIDTH):
            maze[0][x] = 1
            maze[MAZE_HEIGHT - 1][x] = 1
        for z in range(MAZE_HEIGHT):
            maze[z][0] = 1
            maze[z][MAZE_WIDTH - 1] = 1
        
        return maze
    
    def load_texture(self, filename):
        """Load a texture from file and return OpenGL texture ID"""
        # Try multiple paths: subfolder first, then current directory
        paths_to_try = [
            f"textures/{filename}",
            filename,
            f"textures/{filename.split('/')[-1]}",  # In case filename already has path
            filename.split('/')[-1]  # Just the filename
        ]
        
        img = None
        loaded_path = None
        for path in paths_to_try:
            try:
                img = pygame.image.load(path)
                loaded_path = path
                break
            except:
                continue
        
        if img is None:
            print(f"Error loading texture {filename}: File not found in any location")
            return None
        
        try:
            width, height = img.get_size()
            texture_data = pygame.image.tostring(img, "RGBA", True)
            
            # Generate texture ID
            texture_id = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, texture_id)
            
            # Set texture parameters
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
            
            # Upload texture data
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, width, height, 0, GL_RGBA, GL_UNSIGNED_BYTE, texture_data)
            
            return texture_id
        except Exception as e:
            print(f"Error loading texture {loaded_path}: {e}")
            return None
    
    def check_collision(self, new_x, new_z):
        """Check if player would collide with walls using AABB collision detection"""
        # Player bounding box (centered at player position)
        player_min_x = new_x - PLAYER_RADIUS - MIN_WALL_DISTANCE
        player_max_x = new_x + PLAYER_RADIUS + MIN_WALL_DISTANCE
        player_min_z = new_z - PLAYER_RADIUS - MIN_WALL_DISTANCE
        player_max_z = new_z + PLAYER_RADIUS + MIN_WALL_DISTANCE
        
        # Check bounds (with small margin to allow movement near edges)
        if (player_min_x < -0.1 or player_max_x > MAZE_WIDTH * CELL_SIZE + 0.1 or
            player_min_z < -0.1 or player_max_z > MAZE_HEIGHT * CELL_SIZE + 0.1):
            return True
        
        # Check all cells that could potentially intersect with player
        min_cell_x = max(0, int(player_min_x / CELL_SIZE))
        max_cell_x = min(MAZE_WIDTH - 1, int(player_max_x / CELL_SIZE))
        min_cell_z = max(0, int(player_min_z / CELL_SIZE))
        max_cell_z = min(MAZE_HEIGHT - 1, int(player_max_z / CELL_SIZE))
        
        # Check each cell in the range
        for cell_z in range(min_cell_z, max_cell_z + 1):
            for cell_x in range(min_cell_x, max_cell_x + 1):
                if self.maze[cell_z][cell_x] == 1:  # Wall cell
                    # Wall bounding box
                    wall_min_x = cell_x * CELL_SIZE
                    wall_max_x = (cell_x + 1) * CELL_SIZE
                    wall_min_z = cell_z * CELL_SIZE
                    wall_max_z = (cell_z + 1) * CELL_SIZE
                    
                    # AABB collision check
                    if not (player_max_x < wall_min_x or player_min_x > wall_max_x or
                            player_max_z < wall_min_z or player_min_z > wall_max_z):
                        return True
        
        return False
    
    def find_path_to_exit(self):
        """Find path from start to exit using BFS"""
        from collections import deque
        start = (1, 1)
        end = (self.exit_x, self.exit_z)
        queue = deque([start])
        visited = {start: None}
        
        directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]
        
        while queue:
            current = queue.popleft()
            if current == end:
                # Reconstruct path
                path = []
                node = end
                while node is not None:
                    path.append(node)
                    node = visited[node]
                return path[::-1]
            
            for dx, dz in directions:
                nx, nz = current[0] + dx, current[1] + dz
                if (0 <= nx < MAZE_WIDTH and 0 <= nz < MAZE_HEIGHT and
                    self.maze[nz][nx] == 0 and (nx, nz) not in visited):
                    queue.append((nx, nz))
                    visited[(nx, nz)] = current
        
        return []  # No path found
    
    def is_dead_end(self, x, z):
        """Check if a cell is a dead end (only one neighbor)"""
        if self.maze[z][x] == 1:  # Wall
            return False
        if (x, z) == (1, 1) or (x, z) == (self.exit_x, self.exit_z):  # Start or exit
            return False
        
        directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]
        neighbors = 0
        for dx, dz in directions:
            nx, nz = x + dx, z + dz
            if (0 <= nx < MAZE_WIDTH and 0 <= nz < MAZE_HEIGHT and
                self.maze[nz][nx] == 0):
                neighbors += 1
        
        return neighbors == 1
    
    def is_far_enough_from_specials(self, x, z, min_distance=2):
        """Check if a cell is at least min_distance away from any special cell"""
        for (sx, sz) in self.special_cells.keys():
            # Manhattan distance
            distance = abs(x - sx) + abs(z - sz)
            if distance < min_distance:
                return False
        return True
    
    def place_specials(self):
        """Place special cells throughout the maze"""
        self.special_cells = {}
        
        # Find main path
        main_path = self.find_path_to_exit()
        main_path_set = set(main_path)
        
        # Find all path cells
        path_cells = []
        for z in range(MAZE_HEIGHT):
            for x in range(MAZE_WIDTH):
                if self.maze[z][x] == 0 and (x, z) != (1, 1) and (x, z) != (self.exit_x, self.exit_z):
                    path_cells.append((x, z))
        
        # Place speed boosts on main path (but not start/exit)
        speed_cells = [cell for cell in main_path if cell not in [(1, 1), (self.exit_x, self.exit_z)]]
        if len(speed_cells) > 0:
            num_speed = min(3, len(speed_cells) // 3)
            attempts = 0
            placed = 0
            while placed < num_speed and attempts < 100:  # Limit attempts to avoid infinite loop
                cell = random.choice(speed_cells)
                if cell not in self.special_cells and self.is_far_enough_from_specials(cell[0], cell[1]):
                    self.special_cells[cell] = CELL_SPEED
                    speed_cells.remove(cell)
                    placed += 1
                attempts += 1
        
        # Place slow zones off main path
        off_path = [cell for cell in path_cells if cell not in main_path_set]
        if len(off_path) > 0:
            num_slow = min(5, len(off_path))
            attempts = 0
            placed = 0
            while placed < num_slow and attempts < 100:
                cell = random.choice(off_path)
                if cell not in self.special_cells and self.is_far_enough_from_specials(cell[0], cell[1]):
                    self.special_cells[cell] = CELL_SLOW
                    off_path.remove(cell)
                    placed += 1
                attempts += 1
        
        # Place reset traps in dead ends
        dead_ends = [cell for cell in path_cells if self.is_dead_end(cell[0], cell[1])]
        if len(dead_ends) > 0:
            num_reset = min(3, len(dead_ends))
            attempts = 0
            placed = 0
            while placed < num_reset and attempts < 100:
                cell = random.choice(dead_ends)
                if cell not in self.special_cells and self.is_far_enough_from_specials(cell[0], cell[1]):
                    self.special_cells[cell] = CELL_RESET
                    dead_ends.remove(cell)
                    placed += 1
                attempts += 1
        
        # Place rotate cells randomly
        available = [cell for cell in path_cells if cell not in self.special_cells]
        if len(available) > 0:
            num_rotate = min(4, len(available))
            attempts = 0
            placed = 0
            while placed < num_rotate and attempts < 100:
                cell = random.choice(available)
                if cell not in self.special_cells and self.is_far_enough_from_specials(cell[0], cell[1]):
                    self.special_cells[cell] = CELL_ROTATE
                    available.remove(cell)
                    placed += 1
                attempts += 1
        
        # Place launch cells (fewer, more special)
        available = [cell for cell in path_cells if cell not in self.special_cells]
        if len(available) > 0:
            num_launch = min(2, len(available))
            attempts = 0
            placed = 0
            while placed < num_launch and attempts < 100:
                cell = random.choice(available)
                if cell not in self.special_cells and self.is_far_enough_from_specials(cell[0], cell[1]):
                    self.special_cells[cell] = CELL_LAUNCH
                    available.remove(cell)
                    placed += 1
                attempts += 1
        
        # Place hint cells
        available = [cell for cell in path_cells if cell not in self.special_cells]
        if len(available) > 0:
            num_hint = min(2, len(available))
            attempts = 0
            placed = 0
            while placed < num_hint and attempts < 100:
                cell = random.choice(available)
                if cell not in self.special_cells and self.is_far_enough_from_specials(cell[0], cell[1]):
                    self.special_cells[cell] = CELL_HINT
                    available.remove(cell)
                    placed += 1
                attempts += 1
    
    def reset_position_only(self):
        """Reset player position only, keeping timer running"""
        self.player.x = self.start_x
        self.player.z = self.start_z
        self.player.y = 0.0
        self.player.yaw = 0.0
        self.player.pitch = 0.0
        self.player.speed_multiplier = 1.0
        self.player.launched = False
        self.player.launch_height = 0.0
        self.player.launch_time = 0.0
        self.speed_effect_active = False
        self.speed_effect_type = None
        self.speed_effect_end_time = 0.0
        self.last_cell = (-1, -1)
        # Don't reset statistics or timer
    
    def reset_to_start(self):
        """Reset player to entrance and reset timer"""
        self.reset_position_only()
        self.start_time = pygame.time.get_ticks()
        self.won = False
        self.finish_time = 0
        # Reset statistics
        self.cells_visited = set()
        self.distance_traveled = 0.0
        self.last_x = self.player.x
        self.last_z = self.player.z
        self.feedback_messages = []
        # Reset rotate cooldown
        self.rotate_cooldown_end = 0.0
    
    def restart_maze(self):
        """Regenerate maze and reset player"""
        self.maze = self.generate_maze()
        self.exit_x = MAZE_WIDTH - 2
        self.exit_z = MAZE_HEIGHT - 2
        self.won = False
        self.special_cells = {}
        self.place_specials()
        self.hint_charges = 3
        self.hint_cooldown_end = 0.0
        self.showing_hint = False
        self.hint_path = []
        self.last_cell = (-1, -1)
        self.reset_to_start()
    
    def get_cell_position(self):
        """Get current cell coordinates (x, z)"""
        cell_x = int(self.player.x / CELL_SIZE)
        cell_z = int(self.player.z / CELL_SIZE)
        return cell_x, cell_z
    
    def check_win_condition(self):
        """Check if player has reached the exit"""
        if self.won:
            return True
        
        cell_x, cell_z = self.get_cell_position()
        if cell_x == self.exit_x and cell_z == self.exit_z:
            if not self.won:
                self.won = True
                self.finish_time = self.get_elapsed_time()
            return True
        return False
    
    def get_elapsed_time(self):
        """Get elapsed time in seconds"""
        elapsed_ms = pygame.time.get_ticks() - self.start_time
        return elapsed_ms / 1000.0
    
    def format_time(self, seconds):
        """Format time as MM:SS.mmm"""
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{minutes:02d}:{secs:02d}.{millis:03d}"
    
    def add_feedback_message(self, message, color=(255, 255, 255)):
        """Add a feedback message to display (only one of each message at a time)"""
        current_time = time.time()
        # Remove any existing message with the same text
        self.feedback_messages = [(msg, col, end_time) for msg, col, end_time in self.feedback_messages 
                                 if msg != message]
        # Add the new message
        self.feedback_messages.append((message, color, current_time + self.feedback_duration))
    
    def handle_special_cell(self, cell_x, cell_z):
        """Handle special cell effects when player enters"""
        if (cell_x, cell_z) not in self.special_cells:
            return
        
        cell_type = self.special_cells[(cell_x, cell_z)]
        
        if cell_type == CELL_SLOW:
            # Start slow effect timer
            self.speed_effect_active = True
            self.speed_effect_type = 'slow'
            self.speed_effect_end_time = time.time() + self.slow_effect_duration
            self.player.speed_multiplier = 0.3  # Slow down
            self.add_feedback_message("SLOW ZONE!", (100, 50, 200))  # Purple
        elif cell_type == CELL_RESET:
            # Reset position only (timer keeps running) - disguised as exit
            self.add_feedback_message("TRAPPED! Reset to start!", (255, 50, 50))  # Red
            self.reset_position_only()
        elif cell_type == CELL_ROTATE:
            # Rotate 90 degrees (with cooldown to prevent infinite rotation)
            current_time = time.time()
            if current_time >= self.rotate_cooldown_end:
                self.player.yaw += 90.0
                self.rotate_cooldown_end = current_time + self.rotate_cooldown_duration
                self.add_feedback_message("ROTATED 90°!", (255, 255, 50))  # Yellow
        elif cell_type == CELL_SPEED:
            # Start speed boost timer
            self.speed_effect_active = True
            self.speed_effect_type = 'speed'
            self.speed_effect_end_time = time.time() + self.speed_effect_duration
            self.player.speed_multiplier = 1.5  # Speed up (reduced from 2.0)
            self.add_feedback_message("SPEED BOOST!", (255, 150, 0))  # Orange
        elif cell_type == CELL_LAUNCH:
            # Launch above walls
            self.player.launched = True
            self.player.launch_time = time.time()
        elif cell_type == CELL_HINT:
            # Show path hint
            current_time = time.time()
            if self.hint_charges > 0 and current_time >= self.hint_cooldown_end:
                self.hint_charges -= 1
                self.hint_cooldown_end = current_time + self.hint_cooldown_duration
                self.showing_hint = True
                self.hint_start_time = current_time
                self.hint_path = self.find_path_to_exit()
            else:
                if self.hint_charges == 0:
                    self.add_feedback_message("NO HINTS LEFT!", (150, 150, 150))  # Gray
                else:
                    remaining = self.hint_cooldown_end - current_time
                    self.add_feedback_message(f"HINT COOLDOWN: {remaining:.1f}s", (150, 150, 150))  # Gray
    
    def handle_input(self, keys, mouse_rel):
        # Handle launch effect
        if self.player.launched:
            elapsed = time.time() - self.player.launch_time
            if elapsed < 3.0:  # Launch for 3 seconds
                # Smooth launch up and down
                if elapsed < 1.5:
                    self.player.launch_height = min(15.0, elapsed * 10.0)
                else:
                    self.player.launch_height = max(0.0, 15.0 - (elapsed - 1.5) * 10.0)
            else:
                self.player.launched = False
                self.player.launch_height = 0.0
        
        # Check and update speed effects
        current_cell = self.get_cell_position()
        current_time = time.time()
        
        # Check if we entered a new cell
        if current_cell != self.last_cell:
            # Track cell visits for statistics
            self.cells_visited.add(current_cell)
            self.handle_special_cell(current_cell[0], current_cell[1])
            self.last_cell = current_cell
        
        # Track distance traveled
        dx = self.player.x - self.last_x
        dz = self.player.z - self.last_z
        self.distance_traveled += math.sqrt(dx * dx + dz * dz)
        self.last_x = self.player.x
        self.last_z = self.player.z
        
        # Check if currently in a speed/slow cell
        in_speed_cell = False
        if current_cell in self.special_cells:
            cell_type = self.special_cells[current_cell]
            if cell_type == CELL_SPEED or cell_type == CELL_SLOW:
                in_speed_cell = True
        
        # Update speed effect timer
        if self.speed_effect_active:
            if current_time >= self.speed_effect_end_time:
                # Effect expired
                if in_speed_cell:
                    # Still in speed/slow cell, keep effect active (will be reset by handle_special_cell on next entry)
                    # But for now, maintain based on current cell
                    if current_cell in self.special_cells:
                        cell_type = self.special_cells[current_cell]
                        if cell_type == CELL_SLOW:
                            self.player.speed_multiplier = 0.3
                        elif cell_type == CELL_SPEED:
                            self.player.speed_multiplier = 1.5
                else:
                    # Not in speed/slow cell and timer expired, reset to normal
                    self.speed_effect_active = False
                    self.speed_effect_type = None
                    self.player.speed_multiplier = 1.0
            else:
                # Effect still active, maintain multiplier
                if self.speed_effect_type == 'slow':
                    self.player.speed_multiplier = 0.3
                elif self.speed_effect_type == 'speed':
                    self.player.speed_multiplier = 1.5
        else:
            # No active effect, check if in speed/slow cell
            if in_speed_cell:
                # In speed/slow cell but effect not active (shouldn't happen, but handle it)
                if current_cell in self.special_cells:
                    cell_type = self.special_cells[current_cell]
                    if cell_type == CELL_SLOW:
                        self.player.speed_multiplier = 0.3
                    elif cell_type == CELL_SPEED:
                        self.player.speed_multiplier = 1.5
            else:
                # Not in speed/slow cell and no active effect, normal speed
                self.player.speed_multiplier = 1.0
        
        # Mouse look
        if mouse_rel[0] != 0 or mouse_rel[1] != 0:
            self.player.yaw -= mouse_rel[0] * MOUSE_SENSITIVITY
            self.player.pitch += mouse_rel[1] * MOUSE_SENSITIVITY
            self.player.pitch = max(-90, min(90, self.player.pitch))
        
        # Movement (only if not launched or if launched, allow looking around)
        if not self.player.launched:
            move_x = 0
            move_z = 0
            current_speed = PLAYER_SPEED * self.player.speed_multiplier
            
            if keys[K_w]:
                move_x += math.sin(math.radians(self.player.yaw)) * current_speed
                move_z += math.cos(math.radians(self.player.yaw)) * current_speed
            if keys[K_s]:
                move_x -= math.sin(math.radians(self.player.yaw)) * current_speed
                move_z -= math.cos(math.radians(self.player.yaw)) * current_speed
            if keys[K_a]:
                move_x += math.cos(math.radians(self.player.yaw)) * current_speed
                move_z -= math.sin(math.radians(self.player.yaw)) * current_speed
            if keys[K_d]:
                move_x -= math.cos(math.radians(self.player.yaw)) * current_speed
                move_z += math.sin(math.radians(self.player.yaw)) * current_speed
            
            # Check collisions before moving
            new_x = self.player.x + move_x
            new_z = self.player.z + move_z
            
            if not self.check_collision(new_x, self.player.z):
                self.player.x = new_x
            if not self.check_collision(self.player.x, new_z):
                self.player.z = new_z
    
    def draw_wall(self, x, z):
        """Draw a wall at the given cell position"""
        world_x = x * CELL_SIZE
        world_z = z * CELL_SIZE
        
        # Enable texturing if texture is loaded
        if self.wall_texture:
            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, self.wall_texture)
            glColor3f(1.0, 1.0, 1.0)  # White color to show texture properly
        else:
            glDisable(GL_TEXTURE_2D)
            glColor3f(0.25, 0.25, 0.25)  # Dark wall (visible without flashlight)
        
        glBegin(GL_QUADS)
        
        # Front face (facing -Z)
        glNormal3f(0.0, 0.0, -1.0)
        if self.wall_texture:
            glTexCoord2f(0.0, 0.0)  # Bottom-left
        glVertex3f(world_x, 0, world_z)
        if self.wall_texture:
            glTexCoord2f(1.0, 0.0)  # Bottom-right
        glVertex3f(world_x + CELL_SIZE, 0, world_z)
        if self.wall_texture:
            glTexCoord2f(1.0, WALL_HEIGHT / CELL_SIZE)  # Top-right (repeat texture vertically)
        glVertex3f(world_x + CELL_SIZE, WALL_HEIGHT, world_z)
        if self.wall_texture:
            glTexCoord2f(0.0, WALL_HEIGHT / CELL_SIZE)  # Top-left
        glVertex3f(world_x, WALL_HEIGHT, world_z)
        
        # Back face (facing +Z)
        glNormal3f(0.0, 0.0, 1.0)
        if self.wall_texture:
            glTexCoord2f(0.0, 0.0)
        glVertex3f(world_x + CELL_SIZE, 0, world_z + CELL_SIZE)
        if self.wall_texture:
            glTexCoord2f(1.0, 0.0)
        glVertex3f(world_x, 0, world_z + CELL_SIZE)
        if self.wall_texture:
            glTexCoord2f(1.0, WALL_HEIGHT / CELL_SIZE)
        glVertex3f(world_x, WALL_HEIGHT, world_z + CELL_SIZE)
        if self.wall_texture:
            glTexCoord2f(0.0, WALL_HEIGHT / CELL_SIZE)
        glVertex3f(world_x + CELL_SIZE, WALL_HEIGHT, world_z + CELL_SIZE)
        
        # Left face (facing -X)
        glNormal3f(-1.0, 0.0, 0.0)
        if self.wall_texture:
            glTexCoord2f(0.0, 0.0)
        glVertex3f(world_x, 0, world_z + CELL_SIZE)
        if self.wall_texture:
            glTexCoord2f(1.0, 0.0)
        glVertex3f(world_x, 0, world_z)
        if self.wall_texture:
            glTexCoord2f(1.0, WALL_HEIGHT / CELL_SIZE)
        glVertex3f(world_x, WALL_HEIGHT, world_z)
        if self.wall_texture:
            glTexCoord2f(0.0, WALL_HEIGHT / CELL_SIZE)
        glVertex3f(world_x, WALL_HEIGHT, world_z + CELL_SIZE)
        
        # Right face (facing +X)
        glNormal3f(1.0, 0.0, 0.0)
        if self.wall_texture:
            glTexCoord2f(0.0, 0.0)
        glVertex3f(world_x + CELL_SIZE, 0, world_z)
        if self.wall_texture:
            glTexCoord2f(1.0, 0.0)
        glVertex3f(world_x + CELL_SIZE, 0, world_z + CELL_SIZE)
        if self.wall_texture:
            glTexCoord2f(1.0, WALL_HEIGHT / CELL_SIZE)
        glVertex3f(world_x + CELL_SIZE, WALL_HEIGHT, world_z + CELL_SIZE)
        if self.wall_texture:
            glTexCoord2f(0.0, WALL_HEIGHT / CELL_SIZE)
        glVertex3f(world_x + CELL_SIZE, WALL_HEIGHT, world_z)
        
        glEnd()
        
        # Draw top face separately (no texture, keep dark)
        glDisable(GL_TEXTURE_2D)
        glColor3f(0.05, 0.05, 0.05)  # Very dark top
        glNormal3f(0.0, 1.0, 0.0)
        glBegin(GL_QUADS)
        glVertex3f(world_x, WALL_HEIGHT, world_z)
        glVertex3f(world_x + CELL_SIZE, WALL_HEIGHT, world_z)
        glVertex3f(world_x + CELL_SIZE, WALL_HEIGHT, world_z + CELL_SIZE)
        glVertex3f(world_x, WALL_HEIGHT, world_z + CELL_SIZE)
        glEnd()
        
        # Re-enable texturing if it was enabled
        if self.wall_texture:
            glEnable(GL_TEXTURE_2D)
    
    def draw_floor(self, x, z):
        """Draw floor tile at the given cell position"""
        world_x = x * CELL_SIZE
        world_z = z * CELL_SIZE
        
        # Enable texturing if texture is loaded
        if self.floor_texture:
            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, self.floor_texture)
            glColor3f(1.0, 1.0, 1.0)  # White color to show texture properly
        else:
            glDisable(GL_TEXTURE_2D)
            glColor3f(0.7, 0.7, 0.7)  # Fallback color
        
        # Use higher ambient material to make it more visible even in dark areas
        glMaterialfv(GL_FRONT, GL_AMBIENT, [0.6, 0.6, 0.6, 1.0])
        glMaterialfv(GL_FRONT, GL_DIFFUSE, [0.7, 0.7, 0.7, 1.0])
        
        glBegin(GL_QUADS)
        glNormal3f(0.0, 1.0, 0.0)  # Floor faces up
        
        # Texture coordinates for floor tile (repeat texture per cell)
        if self.floor_texture:
            glTexCoord2f(0.0, 0.0)  # Bottom-left
        glVertex3f(world_x, 0, world_z)
        
        if self.floor_texture:
            glTexCoord2f(1.0, 0.0)  # Bottom-right
        glVertex3f(world_x + CELL_SIZE, 0, world_z)
        
        if self.floor_texture:
            glTexCoord2f(1.0, 1.0)  # Top-right
        glVertex3f(world_x + CELL_SIZE, 0, world_z + CELL_SIZE)
        
        if self.floor_texture:
            glTexCoord2f(0.0, 1.0)  # Top-left
        glVertex3f(world_x, 0, world_z + CELL_SIZE)
        
        glEnd()
    
    def draw_exit(self, x, z):
        """Draw exit marker with glowing effect"""
        world_x = x * CELL_SIZE
        world_z = z * CELL_SIZE
        
        # Animated glow effect using time - much brighter and more noticeable
        glow = 0.7 + 0.3 * math.sin(time.time() * 4.0)  # Stronger pulsing effect
        
        # Draw very bright glowing floor (bright green)
        glColor3f(0.3 * glow, 1.5 * glow, 0.3 * glow)  # Much brighter green
        glBegin(GL_QUADS)
        glNormal3f(0.0, 1.0, 0.0)
        glVertex3f(world_x, 0, world_z)
        glVertex3f(world_x + CELL_SIZE, 0, world_z)
        glVertex3f(world_x + CELL_SIZE, 0, world_z + CELL_SIZE)
        glVertex3f(world_x, 0, world_z + CELL_SIZE)
        glEnd()
        
        # Draw a taller, brighter glowing pillar in the center
        pillar_size = 0.4
        pillar_height = 2.5  # Taller pillar
        center_x = world_x + CELL_SIZE / 2
        center_z = world_z + CELL_SIZE / 2
        
        glColor3f(0.0, 2.0 * glow, 0.0)  # Very bright green
        glBegin(GL_QUADS)
        # Front (facing -Z)
        glNormal3f(0.0, 0.0, -1.0)
        glVertex3f(center_x - pillar_size, 0, center_z - pillar_size)
        glVertex3f(center_x + pillar_size, 0, center_z - pillar_size)
        glVertex3f(center_x + pillar_size, pillar_height, center_z - pillar_size)
        glVertex3f(center_x - pillar_size, pillar_height, center_z - pillar_size)
        # Back (facing +Z)
        glNormal3f(0.0, 0.0, 1.0)
        glVertex3f(center_x + pillar_size, 0, center_z + pillar_size)
        glVertex3f(center_x - pillar_size, 0, center_z + pillar_size)
        glVertex3f(center_x - pillar_size, pillar_height, center_z + pillar_size)
        glVertex3f(center_x + pillar_size, pillar_height, center_z + pillar_size)
        # Left (facing -X)
        glNormal3f(-1.0, 0.0, 0.0)
        glVertex3f(center_x - pillar_size, 0, center_z + pillar_size)
        glVertex3f(center_x - pillar_size, 0, center_z - pillar_size)
        glVertex3f(center_x - pillar_size, pillar_height, center_z - pillar_size)
        glVertex3f(center_x - pillar_size, pillar_height, center_z + pillar_size)
        # Right (facing +X)
        glNormal3f(1.0, 0.0, 0.0)
        glVertex3f(center_x + pillar_size, 0, center_z - pillar_size)
        glVertex3f(center_x + pillar_size, 0, center_z + pillar_size)
        glVertex3f(center_x + pillar_size, pillar_height, center_z + pillar_size)
        glVertex3f(center_x + pillar_size, pillar_height, center_z - pillar_size)
        # Top
        glColor3f(0.0, 2.5 * glow, 0.0)  # Even brighter top
        glNormal3f(0.0, 1.0, 0.0)
        glVertex3f(center_x - pillar_size, pillar_height, center_z - pillar_size)
        glVertex3f(center_x + pillar_size, pillar_height, center_z - pillar_size)
        glVertex3f(center_x + pillar_size, pillar_height, center_z + pillar_size)
        glVertex3f(center_x - pillar_size, pillar_height, center_z + pillar_size)
        glEnd()
        
        # Add normals to pillar faces for proper lighting
        # (Normals are already set per face above)
    
    def draw_moon(self, x, y, z):
        """Draw a moon in the sky"""
        # Save current matrix
        glPushMatrix()
        
        # Translate to moon position
        glTranslatef(x, y, z)
        
        # Disable lighting for the moon itself (it emits light)
        glDisable(GL_LIGHTING)
        
        # Draw moon as a bright circle/sphere
        moon_radius = 1.5
        segments = 32
        
        # Moon color (bright white with slight blue tint)
        glColor3f(0.9, 0.9, 0.95)
        
        # Draw moon as a filled circle (billboard style - always facing camera)
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(0, 0, 0)  # Center
        for i in range(segments + 1):
            angle = 2.0 * math.pi * i / segments
            glVertex3f(math.cos(angle) * moon_radius, math.sin(angle) * moon_radius, 0)
        glEnd()
        
        # Re-enable lighting
        glEnable(GL_LIGHTING)
        
        # Restore matrix
        glPopMatrix()
    
    def draw_ceiling(self, x, z):
        """Draw ceiling tile at the given cell position"""
        world_x = x * CELL_SIZE
        world_z = z * CELL_SIZE
        
        # Enable texturing if texture is loaded
        if self.ceiling_texture:
            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, self.ceiling_texture)
            glColor3f(1.0, 1.0, 1.0)  # White color to show texture properly
        else:
            glDisable(GL_TEXTURE_2D)
            glColor3f(0.0, 0.0, 0.0)  # Fallback black ceiling
        
        # Use lower ambient/diffuse to keep ceiling dark but visible
        glMaterialfv(GL_FRONT, GL_AMBIENT, [0.2, 0.2, 0.2, 1.0])
        glMaterialfv(GL_FRONT, GL_DIFFUSE, [0.3, 0.3, 0.3, 1.0])
        
        glBegin(GL_QUADS)
        glNormal3f(0.0, -1.0, 0.0)  # Ceiling faces down
        
        # Texture coordinates for ceiling tile (repeat texture per cell)
        if self.ceiling_texture:
            glTexCoord2f(0.0, 0.0)  # Bottom-left
        glVertex3f(world_x, WALL_HEIGHT, world_z)
        
        if self.ceiling_texture:
            glTexCoord2f(1.0, 0.0)  # Bottom-right
        glVertex3f(world_x + CELL_SIZE, WALL_HEIGHT, world_z)
        
        if self.ceiling_texture:
            glTexCoord2f(1.0, 1.0)  # Top-right
        glVertex3f(world_x + CELL_SIZE, WALL_HEIGHT, world_z + CELL_SIZE)
        
        if self.ceiling_texture:
            glTexCoord2f(0.0, 1.0)  # Top-left
        glVertex3f(world_x, WALL_HEIGHT, world_z + CELL_SIZE)
        
        glEnd()
    
    def draw_special_cell(self, x, z, cell_type):
        """Draw visual indicator for special cell with better integration"""
        world_x = x * CELL_SIZE
        world_z = z * CELL_SIZE
        center_x = world_x + CELL_SIZE / 2
        center_z = world_z + CELL_SIZE / 2
        border_width = 0.15  # Width of glowing border
        marker_height = 0.8  # Height of 3D marker
        
        # Get glow value for pulsing effect
        current_time = time.time()
        
        # Make slow and rotate traps invisible
        if cell_type == CELL_SLOW or cell_type == CELL_ROTATE:
            return  # Don't draw anything for invisible traps
        
        # Draw glowing border around the cell (doesn't cover floor texture)
        if cell_type == CELL_RESET:
            # Disguise as exit - use green glow like the real exit
            glow = 0.7 + 0.3 * math.sin(current_time * 4.0)  # Same as exit
            color = (0.3 * glow, 1.5 * glow, 0.3 * glow)  # Bright green like exit
        elif cell_type == CELL_SPEED:
            glow = 0.6 + 0.4 * math.sin(current_time * 4.0)
            color = (1.0 * glow, 0.6 * glow, 0.0)
        elif cell_type == CELL_LAUNCH:
            glow = 0.4 + 0.6 * math.sin(current_time * 3.5)
            color = (0.1 * glow, 0.8 * glow, 0.9 * glow)
        elif cell_type == CELL_HINT:
            glow = 0.5 + 0.5 * math.sin(current_time * 2.0)
            color = (0.9 * glow, 0.1 * glow, 0.9 * glow)
        else:
            return
        
        # Set emissive material for glow effect
        glMaterialfv(GL_FRONT, GL_EMISSION, [color[0], color[1], color[2], 1.0])
        glColor3f(color[0], color[1], color[2])
        
        # For reset trap, draw it like the exit (full floor glow)
        if cell_type == CELL_RESET:
            # Draw glowing floor like exit
            glDisable(GL_TEXTURE_2D)
            glBegin(GL_QUADS)
            glNormal3f(0.0, 1.0, 0.0)
            glVertex3f(world_x, 0.01, world_z)
            glVertex3f(world_x + CELL_SIZE, 0.01, world_z)
            glVertex3f(world_x + CELL_SIZE, 0.01, world_z + CELL_SIZE)
            glVertex3f(world_x, 0.01, world_z + CELL_SIZE)
            glEnd()
        else:
            # Draw glowing border (4 edges of the cell) for other special cells
            glDisable(GL_TEXTURE_2D)
            glBegin(GL_QUADS)
            
            # Top edge
            glNormal3f(0.0, 1.0, 0.0)
            glVertex3f(world_x, 0.01, world_z)
            glVertex3f(world_x + CELL_SIZE, 0.01, world_z)
            glVertex3f(world_x + CELL_SIZE, 0.01, world_z + border_width)
            glVertex3f(world_x, 0.01, world_z + border_width)
            
            # Bottom edge
            glVertex3f(world_x, 0.01, world_z + CELL_SIZE - border_width)
            glVertex3f(world_x + CELL_SIZE, 0.01, world_z + CELL_SIZE - border_width)
            glVertex3f(world_x + CELL_SIZE, 0.01, world_z + CELL_SIZE)
            glVertex3f(world_x, 0.01, world_z + CELL_SIZE)
            
            # Left edge
            glVertex3f(world_x, 0.01, world_z + border_width)
            glVertex3f(world_x + border_width, 0.01, world_z + border_width)
            glVertex3f(world_x + border_width, 0.01, world_z + CELL_SIZE - border_width)
            glVertex3f(world_x, 0.01, world_z + CELL_SIZE - border_width)
            
            # Right edge
            glVertex3f(world_x + CELL_SIZE - border_width, 0.01, world_z + border_width)
            glVertex3f(world_x + CELL_SIZE, 0.01, world_z + border_width)
            glVertex3f(world_x + CELL_SIZE, 0.01, world_z + CELL_SIZE - border_width)
            glVertex3f(world_x + CELL_SIZE - border_width, 0.01, world_z + CELL_SIZE - border_width)
            
            glEnd()
        
        # For reset trap, draw green pillar like exit (no pedestal)
        if cell_type == CELL_RESET:
            glPushMatrix()
            glTranslatef(center_x, 0.0, center_z)
            pillar_size = 0.4
            pillar_height = 2.5
            glow = 0.7 + 0.3 * math.sin(current_time * 4.0)
            
            # Use green color like exit
            glColor3f(0.0, 2.0 * glow, 0.0)
            glBegin(GL_QUADS)
            # Front (facing -Z)
            glNormal3f(0.0, 0.0, -1.0)
            glVertex3f(-pillar_size, 0.0, -pillar_size)
            glVertex3f(pillar_size, 0.0, -pillar_size)
            glVertex3f(pillar_size, pillar_height, -pillar_size)
            glVertex3f(-pillar_size, pillar_height, -pillar_size)
            # Back (facing +Z)
            glNormal3f(0.0, 0.0, 1.0)
            glVertex3f(pillar_size, 0.0, pillar_size)
            glVertex3f(-pillar_size, 0.0, pillar_size)
            glVertex3f(-pillar_size, pillar_height, pillar_size)
            glVertex3f(pillar_size, pillar_height, pillar_size)
            # Left (facing -X)
            glNormal3f(-1.0, 0.0, 0.0)
            glVertex3f(-pillar_size, 0.0, pillar_size)
            glVertex3f(-pillar_size, 0.0, -pillar_size)
            glVertex3f(-pillar_size, pillar_height, -pillar_size)
            glVertex3f(-pillar_size, pillar_height, pillar_size)
            # Right (facing +X)
            glNormal3f(1.0, 0.0, 0.0)
            glVertex3f(pillar_size, 0.0, -pillar_size)
            glVertex3f(pillar_size, 0.0, pillar_size)
            glVertex3f(pillar_size, pillar_height, pillar_size)
            glVertex3f(pillar_size, pillar_height, -pillar_size)
            # Top
            glNormal3f(0.0, 1.0, 0.0)
            glVertex3f(-pillar_size, pillar_height, -pillar_size)
            glVertex3f(pillar_size, pillar_height, -pillar_size)
            glVertex3f(pillar_size, pillar_height, pillar_size)
            glVertex3f(-pillar_size, pillar_height, pillar_size)
            glEnd()
            glPopMatrix()
            # Reset emission
            glMaterialfv(GL_FRONT, GL_EMISSION, [0.0, 0.0, 0.0, 1.0])
            return  # Skip the rest for reset trap
        
        # Draw 3D marker/pedestal in center for other special cells
        marker_size = 0.3
        glPushMatrix()
        glTranslatef(center_x, 0.0, center_z)
        
        # Draw pedestal base
        glBegin(GL_QUADS)
        # Top face
        glNormal3f(0.0, 1.0, 0.0)
        glVertex3f(-marker_size, 0.2, -marker_size)
        glVertex3f(marker_size, 0.2, -marker_size)
        glVertex3f(marker_size, 0.2, marker_size)
        glVertex3f(-marker_size, 0.2, marker_size)
        
        # Side faces
        glNormal3f(0.0, 0.0, -1.0)
        glVertex3f(-marker_size, 0.0, -marker_size)
        glVertex3f(marker_size, 0.0, -marker_size)
        glVertex3f(marker_size, 0.2, -marker_size)
        glVertex3f(-marker_size, 0.2, -marker_size)
        
        glNormal3f(0.0, 0.0, 1.0)
        glVertex3f(marker_size, 0.0, marker_size)
        glVertex3f(-marker_size, 0.0, marker_size)
        glVertex3f(-marker_size, 0.2, marker_size)
        glVertex3f(marker_size, 0.2, marker_size)
        
        glNormal3f(-1.0, 0.0, 0.0)
        glVertex3f(-marker_size, 0.0, marker_size)
        glVertex3f(-marker_size, 0.0, -marker_size)
        glVertex3f(-marker_size, 0.2, -marker_size)
        glVertex3f(-marker_size, 0.2, marker_size)
        
        glNormal3f(1.0, 0.0, 0.0)
        glVertex3f(marker_size, 0.0, -marker_size)
        glVertex3f(marker_size, 0.0, marker_size)
        glVertex3f(marker_size, 0.2, marker_size)
        glVertex3f(marker_size, 0.2, -marker_size)
        glEnd()
        
        # Draw symbol on top based on cell type
        symbol_y = 0.25
        if cell_type == CELL_LAUNCH:
            # Upward arrow
            glColor3f(1.0, 1.0, 1.0)
            glBegin(GL_TRIANGLES)
            glNormal3f(0.0, 1.0, 0.0)
            glVertex3f(0.0, symbol_y, 0.0)
            glVertex3f(-0.2, symbol_y + 0.3, 0.0)
            glVertex3f(0.2, symbol_y + 0.3, 0.0)
            glEnd()
        elif cell_type == CELL_HINT:
            # Question mark (simplified as a circle with line)
            glColor3f(1.0, 1.0, 1.0)
            glLineWidth(3.0)
            glBegin(GL_LINES)
            # Draw a simple "?" shape
            glVertex3f(0.0, symbol_y, 0.0)
            glVertex3f(0.0, symbol_y + 0.2, 0.0)
            glVertex3f(0.0, symbol_y + 0.2, 0.0)
            glVertex3f(0.1, symbol_y + 0.3, 0.0)
            glEnd()
            # Draw circle for question mark
            glBegin(GL_LINE_LOOP)
            for i in range(8):
                angle = i * 2 * math.pi / 8
                glVertex3f(0.1 * math.cos(angle), symbol_y + 0.4, 0.1 * math.sin(angle))
            glEnd()
        elif cell_type == CELL_ROTATE:
            # Rotating arrows (circular pattern)
            glColor3f(1.0, 1.0, 1.0)
            glBegin(GL_LINES)
            for i in range(4):
                angle = i * math.pi / 2 + current_time
                x1 = 0.15 * math.cos(angle)
                z1 = 0.15 * math.sin(angle)
                x2 = 0.25 * math.cos(angle)
                z2 = 0.25 * math.sin(angle)
                glVertex3f(x1, symbol_y, z1)
                glVertex3f(x2, symbol_y, z2)
            glEnd()
        elif cell_type == CELL_SPEED:
            # Speed lines (forward arrows)
            glColor3f(1.0, 1.0, 1.0)
            glBegin(GL_LINES)
            for i in range(3):
                offset = (i - 1) * 0.1
                glVertex3f(offset - 0.1, symbol_y, -0.1)
                glVertex3f(offset, symbol_y, 0.0)
                glVertex3f(offset, symbol_y, 0.0)
                glVertex3f(offset + 0.1, symbol_y, -0.1)
            glEnd()
        elif cell_type == CELL_SLOW:
            # Slow symbol (horizontal lines)
            glColor3f(1.0, 1.0, 1.0)
            glBegin(GL_LINES)
            for i in range(3):
                y_pos = symbol_y + i * 0.05
                glVertex3f(-0.15, y_pos, 0.0)
                glVertex3f(0.15, y_pos, 0.0)
            glEnd()
        
        glPopMatrix()
        
        # Reset emission
        glMaterialfv(GL_FRONT, GL_EMISSION, [0.0, 0.0, 0.0, 1.0])
    
    def draw_hint_path(self):
        """Draw hint path as glowing lines"""
        if not self.showing_hint or len(self.hint_path) < 2:
            return
        
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        
        # Draw thicker, brighter path
        glow = 0.9 + 0.1 * math.sin(time.time() * 6.0)  # Brighter and faster pulsing
        glLineWidth(6.0)  # Much thicker line
        glColor3f(1.0 * glow, 1.0 * glow, 0.0)  # Bright yellow
        
        glBegin(GL_LINE_STRIP)
        for x, z in self.hint_path:
            world_x = x * CELL_SIZE + CELL_SIZE / 2
            world_z = z * CELL_SIZE + CELL_SIZE / 2
            glVertex3f(world_x, 0.6, world_z)  # Slightly higher
        glEnd()
        
        # Draw glowing markers at each path point for extra visibility
        glPointSize(8.0)
        glColor3f(1.0, 1.0, 0.0)  # Bright yellow points
        glBegin(GL_POINTS)
        for x, z in self.hint_path:
            world_x = x * CELL_SIZE + CELL_SIZE / 2
            world_z = z * CELL_SIZE + CELL_SIZE / 2
            glVertex3f(world_x, 0.6, world_z)
        glEnd()
        
        glPointSize(1.0)
        glLineWidth(1.0)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
    
    def draw_maze(self):
        """Draw the entire maze"""
        for z in range(MAZE_HEIGHT):
            for x in range(MAZE_WIDTH):
                if self.maze[z][x] == 1:
                    # Draw wall
                    self.draw_wall(x, z)
                else:
                    # Check if this is the exit
                    if x == self.exit_x and z == self.exit_z:
                        # Draw exit with special marker
                        self.draw_exit(x, z)
                    else:
                        # Draw floor and ceiling
                        self.draw_floor(x, z)
                    self.draw_ceiling(x, z)
                    
                    # Draw special cell indicator if present
                    if (x, z) in self.special_cells:
                        self.draw_special_cell(x, z, self.special_cells[(x, z)])
        
        # Draw hint path if active
        self.draw_hint_path()
    
    def render_text(self, text, x, y, color=(255, 255, 255), font=None):
        """Render text using pygame font and OpenGL"""
        # Switch to 2D rendering mode
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, self.width, self.height, 0, -1, 1)
        
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        
        # Disable depth test and lighting for text
        glDisable(GL_DEPTH_TEST)
        glDisable(GL_LIGHTING)  # Disable lighting so text colors aren't affected
        
        # Use specified font or default
        if font is None:
            font = self.font
        
        # Render text to surface
        text_surface = font.render(text, True, color)
        text_data = pygame.image.tostring(text_surface, "RGBA", True)
        
        # Create texture
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        
        texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, texture)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, text_surface.get_width(), 
                     text_surface.get_height(), 0, GL_RGBA, GL_UNSIGNED_BYTE, text_data)
        
        # Draw textured quad (flip texture coordinates vertically)
        glColor3f(1.0, 1.0, 1.0)
        glBegin(GL_QUADS)
        glTexCoord2f(0, 1)  # Bottom-left of texture
        glVertex2f(x, y)
        glTexCoord2f(1, 1)  # Bottom-right of texture
        glVertex2f(x + text_surface.get_width(), y)
        glTexCoord2f(1, 0)  # Top-right of texture
        glVertex2f(x + text_surface.get_width(), y + text_surface.get_height())
        glTexCoord2f(0, 0)  # Top-left of texture
        glVertex2f(x, y + text_surface.get_height())
        glEnd()
        
        # Clean up
        glDeleteTextures(1, [texture])
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)  # Re-enable lighting after text rendering
        
        # Restore matrices
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
    
    def draw_legend_menu(self):
        """Draw legend menu showing all special cell types"""
        if not self.show_legend:
            return
        
        # Draw semi-transparent background
        glMatrixMode(GL_PROJECTION)
        glPushMatrix()
        glLoadIdentity()
        glOrtho(0, self.width, self.height, 0, -1, 1)
        
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        
        # Dark background
        glColor4f(0.0, 0.0, 0.0, 0.7)  # Black with 70% opacity
        menu_width = 600
        menu_height = 820
        menu_x = self.width // 2 - menu_width // 2
        menu_y = self.height // 2 - menu_height // 2
        
        glBegin(GL_QUADS)
        glVertex2f(menu_x, menu_y)
        glVertex2f(menu_x + menu_width, menu_y)
        glVertex2f(menu_x + menu_width, menu_y + menu_height)
        glVertex2f(menu_x, menu_y + menu_height)
        glEnd()
        
        # White border (thicker and more visible)
        glColor3f(1.0, 1.0, 1.0)
        glLineWidth(4.0)
        glBegin(GL_LINE_LOOP)
        glVertex2f(menu_x, menu_y)
        glVertex2f(menu_x + menu_width, menu_y)
        glVertex2f(menu_x + menu_width, menu_y + menu_height)
        glVertex2f(menu_x, menu_y + menu_height)
        glEnd()
        glLineWidth(1.0)
        
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
        
        glPopMatrix()
        glMatrixMode(GL_PROJECTION)
        glPopMatrix()
        glMatrixMode(GL_MODELVIEW)
        
        # Draw legend text (ensuring all text fits within menu bounds)
        start_y = menu_y + 30
        x_pos = menu_x + 30
        right_margin = menu_x + menu_width - 30  # Right boundary
        
        # Title
        self.render_text("LEGEND - Special Cells", x_pos, start_y, (255, 255, 0))
        start_y += 50
        
        # Power-ups section
        self.render_text("POWER-UPS:", x_pos, start_y, (0, 255, 0))
        start_y += 35
        
        power_ups = [
            ("ORANGE - Speed Boost", "Increases speed by 50% for 2s", (255, 153, 0)),
            ("CYAN - Launch Pad", "Launches you above walls to see maze", (0, 255, 255)),
            ("MAGENTA - Hint Cell", "Shows path to exit (3 charges, 5s cooldown)", (255, 0, 255)),
        ]
        
        for i, (name, desc, color) in enumerate(power_ups):
            self.render_text(name, x_pos, start_y + i * 50, color)
            # Wrap long descriptions if needed
            desc_text = desc
            if len(desc) > 50:  # Approximate character limit
                # Split long descriptions
                words = desc.split()
                line1 = ""
                line2 = ""
                for word in words:
                    if len(line1 + word) < 50:
                        line1 += word + " "
                    else:
                        line2 += word + " "
                self.render_text(line1.strip(), x_pos + 25, start_y + i * 50 + 25, (200, 200, 200))
                if line2:
                    self.render_text(line2.strip(), x_pos + 25, start_y + i * 50 + 47, (200, 200, 200))
            else:
                self.render_text(desc_text, x_pos + 25, start_y + i * 50 + 25, (200, 200, 200))
        
        start_y += len(power_ups) * 50 + 20
        
        # Traps section
        self.render_text("TRAPS:", x_pos, start_y, (255, 0, 0))
        start_y += 35
        
        traps = [
            ("Slow Zone", "Reduces speed to 30% for 6s", (200, 200, 200)),
            ("Fake Exit", "Imposter exit! Sends you back to the start", (200, 200, 200)),
            ("Rotate", "Instantly rotates you 90 degrees", (200, 200, 200)),
        ]
        
        for i, (name, desc, color) in enumerate(traps):
            self.render_text(name, x_pos, start_y + i * 50, color)
            self.render_text(desc, x_pos + 25, start_y + i * 50 + 25, (200, 200, 200))
        
        start_y += len(traps) * 50 + 20
        
        # Exit
        self.render_text("GREEN GLOW - Exit", x_pos, start_y, (0, 255, 0))
        self.render_text("Maze completion point", x_pos + 25, start_y + 25, (200, 200, 200))
        start_y += 50
        
        # Instructions
        start_y += 20
        self.render_text("Controls:", x_pos, start_y, (255, 255, 255))
        start_y += 30
        
        controls = [
            "WASD - Move",
            "Mouse - Look around",
            "R - Reset to start",
            "N - New maze",
            "L - Toggle this legend",
            "ESC - Exit"
        ]
        
        for i, control in enumerate(controls):
            self.render_text(control, x_pos + 25, start_y + i * 25, (200, 200, 200))
        
        # Ensure bottom padding
        final_y = start_y + len(controls) * 25 + 30
        # Verify everything fits (should be less than menu_height)
    
    def render(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        # Set up camera
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        
        # Calculate look direction
        forward_x = math.sin(math.radians(self.player.yaw))
        forward_z = math.cos(math.radians(self.player.yaw))
        look_x = self.player.x + forward_x
        look_z = self.player.z + forward_z
        look_y = PLAYER_HEIGHT + math.sin(math.radians(self.player.pitch))
        
        # Adjust camera height for launch effect
        camera_height = PLAYER_HEIGHT + self.player.launch_height
        
        gluLookAt(
            self.player.x, camera_height, self.player.z,
            look_x, look_y + self.player.launch_height, look_z,
            0, 1, 0
        )
        
        # Update flashlight position and direction every frame
        # Position the light at the player's camera
        glLightfv(GL_LIGHT0, GL_POSITION, [self.player.x, camera_height, self.player.z, 1.0])
        
        # Compute forward direction using yaw + pitch
        pitch_rad = math.radians(self.player.pitch)
        yaw_rad = math.radians(self.player.yaw)
        
        # Calculate direction vector
        dir_x = math.sin(yaw_rad) * math.cos(pitch_rad)
        dir_y = -math.sin(pitch_rad)  # Negative because looking down is positive pitch
        dir_z = math.cos(yaw_rad) * math.cos(pitch_rad)
        
        # Set spotlight direction (in eye/camera space after gluLookAt)
        glLightfv(GL_LIGHT0, GL_SPOT_DIRECTION, [dir_x, dir_y, dir_z])
        
        # Set up moonlight - directional light from above (in world space, before camera transform)
        # Position moon in the sky (high above, slightly offset)
        moon_x = MAZE_WIDTH * CELL_SIZE / 2
        moon_y = 25.0  # High in the sky
        moon_z = MAZE_HEIGHT * CELL_SIZE / 2
        
        # Directional light pointing down (w=0 means directional, not positional)
        glLightfv(GL_LIGHT1, GL_POSITION, [0.0, -1.0, 0.0, 0.0])  # Directional light pointing down
        
        # Draw moon in the sky
        self.draw_moon(moon_x, moon_y, moon_z)
        
        # Draw scene
        self.draw_maze()
        
        # Draw legend menu if enabled
        self.draw_legend_menu()
        
        # Render UI text (position and time)
        cell_x, cell_z = self.get_cell_position()
        
        if self.won:
            # Enhanced win screen with statistics
            elapsed_time = self.finish_time
            time_str = self.format_time(elapsed_time)
            
            # Calculate statistics
            cells_visited_count = len(self.cells_visited)
            total_cells = MAZE_WIDTH * MAZE_HEIGHT
            coverage = (cells_visited_count / total_cells) * 100
            distance_str = f"{self.distance_traveled:.1f}"
            
            # Draw semi-transparent overlay
            glDisable(GL_LIGHTING)
            glDisable(GL_DEPTH_TEST)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glColor4f(0.0, 0.0, 0.0, 0.7)  # Dark semi-transparent background
            glBegin(GL_QUADS)
            glVertex2f(0, 0)
            glVertex2f(self.width, 0)
            glVertex2f(self.width, self.height)
            glVertex2f(0, self.height)
            glEnd()
            glDisable(GL_BLEND)
            glEnable(GL_DEPTH_TEST)
            glEnable(GL_LIGHTING)
            
            # Win message (large and celebratory) - properly centered
            win_text = "MAZE COMPLETE!"
            win_surface = self.large_font.render(win_text, True, (0, 255, 0))
            win_width = win_surface.get_width()
            win_x = (self.width - win_width) // 2
            self.render_text(win_text, win_x, self.height // 2 - 150, (0, 255, 0), self.large_font)
            
            # Statistics - all left-aligned at same position for uniformity
            stats_start_x = self.width // 2 - 200  # Fixed left position for all stats
            stats_y = self.height // 2 - 50  # Lowered from -80 to -50 for more spacing from title
            
            # All stats use the same color for uniformity
            stats_color = (255, 255, 255)  # White for all stats
            
            # Time
            time_text = f"Time: {time_str}"
            self.render_text(time_text, stats_start_x, stats_y, stats_color)
            stats_y += 40
            
            # Distance
            distance_text = f"Distance Traveled: {distance_str} units"
            self.render_text(distance_text, stats_start_x, stats_y, stats_color)
            stats_y += 40
            
            # Cells Visited
            cells_text = f"Cells Visited: {cells_visited_count} / {total_cells} ({coverage:.1f}%)"
            self.render_text(cells_text, stats_start_x, stats_y, stats_color)
            
            # Instructions - properly centered
            restart_text = "Press R to restart or N for new maze"
            restart_surface = self.font.render(restart_text, True, (150, 150, 255))
            restart_width = restart_surface.get_width()
            restart_x = (self.width - restart_width) // 2
            self.render_text(restart_text, restart_x, self.height // 2 + 100, (150, 150, 255))
        else:
            elapsed_time = self.get_elapsed_time()
            time_str = self.format_time(elapsed_time)
            
            # Update hint cooldown and display duration
            current_time = time.time()
            
            # Clean up expired feedback messages
            self.feedback_messages = [(msg, color, end_time) for msg, color, end_time in self.feedback_messages 
                                     if current_time < end_time]
            
            # Check if hint display duration expired
            if self.showing_hint:
                elapsed_display = current_time - self.hint_start_time
                if elapsed_display >= self.hint_display_duration:
                    self.showing_hint = False
            
            position_text = f"Position: ({cell_x}, {cell_z})"
            time_text = f"Time: {time_str}"
            hint_text = f"Hints: {self.hint_charges}"
            if current_time < self.hint_cooldown_end:
                remaining = int(self.hint_cooldown_end - current_time) + 1
                hint_text += f" (Cooldown: {remaining}s)"
            
            # Render text in top-left corner
            self.render_text(position_text, 10, 10)
            self.render_text(time_text, 10, 50)
            self.render_text(hint_text, 10, 90)
            self.render_text("L for legend", 10, 130, (150, 150, 150))
            
            # Display feedback messages (centered, only one at a time)
            if self.feedback_messages:
                message_y = self.height // 2 - 100
                # Show only the most recent message (since duplicates are prevented)
                message, color, end_time = self.feedback_messages[-1]
                # Calculate fade effect
                time_left = end_time - current_time
                fade = min(1.0, time_left / 0.5)  # Fade in last 0.5 seconds
                faded_color = tuple(int(c * fade) for c in color)
                
                # Get actual text width for proper centering
                text_surface = self.large_font.render(message, True, faded_color)
                msg_width = text_surface.get_width()
                msg_x = (self.width - msg_width) // 2
                self.render_text(message, msg_x, message_y, faded_color, self.large_font)
            
            # Show speed effect timer
            y_offset = 170
            if self.speed_effect_active:
                current_time = time.time()
                remaining = max(0.0, self.speed_effect_end_time - current_time)
                if remaining > 0:
                    if self.speed_effect_type == 'speed':
                        effect_text = f"Speed Boost: {remaining:.1f}s"
                        effect_color = (255, 153, 0)  # Orange
                    elif self.speed_effect_type == 'slow':
                        effect_text = f"Slow Zone: {remaining:.1f}s"
                        effect_color = (128, 51, 204)  # Blue/purple
                    self.render_text(effect_text, 10, y_offset, effect_color)
                    y_offset += 40
            
            # Show launch status (centered, bold, large)
            if self.player.launched:
                launch_text = "LAUNCHED!"
                # Render text to get actual width for centering
                temp_surface = self.large_font.render(launch_text, True, (255, 255, 0))
                text_width = temp_surface.get_width()
                text_height = temp_surface.get_height()
                text_x = (self.width - text_width) // 2
                text_y = self.height // 2 - text_height // 2  # Center vertically
                # Render with bright yellow color for prominence
                self.render_text(launch_text, text_x, text_y, (255, 255, 0), self.large_font)
        
        pygame.display.flip()
    
    def run(self):
        clock = pygame.time.Clock()
        running = True
        
        while running:
            # Handle events
            keys = pygame.key.get_pressed()
            mouse_rel = pygame.mouse.get_rel()
            
            for event in pygame.event.get():
                if event.type == QUIT:
                    running = False
                elif event.type == KEYDOWN:
                    if event.key == K_ESCAPE:
                        running = False
                    elif event.key == K_r:
                        # Reset to entrance (works even after winning)
                        self.reset_to_start()
                    elif event.key == K_n:
                        # Restart and regenerate maze (works even after winning)
                        self.restart_maze()
                    elif event.key == K_l:
                        # Toggle legend menu
                        self.show_legend = not self.show_legend
            
            # Check win condition
            self.check_win_condition()
            
            # Handle input (only allow movement if not won, but allow reset keys)
            if not self.won:
                self.handle_input(keys, mouse_rel)
            
            # Render
            self.render()
            
            clock.tick(60)
        
        pygame.quit()

if __name__ == "__main__":
    game = FirstPersonGame()
    game.run()
