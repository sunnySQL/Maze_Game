# Maze Game - First Person 3D Maze Runner

A first-person 3D maze exploration game built with Python, Pygame, and OpenGL. Navigate through procedurally generated mazes, avoid traps, collect power-ups, and find your way to the exit as quickly as possible!

## Game Overview

You are trapped in a dark, randomly generated 15x15 maze. Your goal is to find the exit (marked by a glowing green pillar) while avoiding traps and utilizing power-ups to help you navigate. The game features dynamic lighting, textured environments, and various special cells that can either help or hinder your progress.

## Screenshots

### Gameplay
![Maze Gameplay](pictures/gameplay.png)

### Exit Screen
![Finish Screen](pictures/finish.png)


## Requirements

### Python Version
- Python 3.6 or higher

### Required Libraries
Install the following Python packages using pip:

```bash
pip install pygame PyOpenGL PyOpenGL_accelerate
```

Or install all at once:
```bash
pip install pygame PyOpenGL PyOpenGL_accelerate
```

### Texture Files
The game requires three texture image files:
- `brick_project.png` - Wall texture
- `floor_texture.png` - Floor texture  
- `ceiling_texture.png` - Ceiling texture

**Note:** These texture files can be placed either:
- In the same directory as `main.py`, OR
- In a `textures/` subfolder (the game will automatically find them)

## Installation & Setup

1. **Clone or download** this repository to your local machine

2. **Install dependencies:**
   ```bash
   pip install pygame PyOpenGL PyOpenGL_accelerate
   ```

3. **Ensure texture files are present:**
   - Place the three PNG texture files in the same directory as `main.py`, OR
   - Create a `textures/` folder and place them there

4. **Run the game:**
   ```bash
   python main.py
   ```

## How to Play

### Objective
Navigate through the maze from the starting position to the exit (glowing green pillar) as quickly as possible.

### Controls

| Key | Action |
|-----|--------|
| **W** | Move forward |
| **A** | Move left (strafe) |
| **S** | Move backward |
| **D** | Move right (strafe) |
| **Mouse** | Look around / Rotate camera |
| **R** | Reset to entrance (resets timer and position) |
| **N** | New maze (generates a new random maze) |
| **L** | Toggle legend menu (shows all special cells and controls) |
| **ESC** | Exit game |

### Gameplay Features

#### Power-Ups

1. **Speed Boost (Orange Glow)**
   - Increases movement speed by 50% for 2 seconds
   - Found along the main path to the exit
   - Look for orange glowing borders

2. **Launch Pad (Cyan Glow)**
   - Launches you high above the walls for 3 seconds
   - Allows you to see the maze layout from above
   - Great for planning your route!

3. **Hint Cell (Magenta Glow)**
   - Shows the optimal path to the exit as a glowing yellow line
   - Limited to 3 charges per maze
   - 5-second cooldown between uses
   - Path hint lasts for 10 seconds

#### Traps

1. **Slow Zone (Invisible)**
   - Reduces movement speed to 30% for 6 seconds
   - Hidden traps placed off the main path
   - No visual indicator - be careful!

2. **Fake Exit (Green Glow - Looks like real exit)**
   - Disguised as the real exit with green glow and pillar
   - Teleports you back to the starting position
   - Timer continues running (doesn't reset)
   - Can you tell the difference from the real exit?

3. **Rotate Trap (Invisible)**
   - Instantly rotates your view 90 degrees
   - 2-second cooldown to prevent infinite spinning
   - No visual warning - disorienting!

#### Exit

- **Real Exit (Bright Green Glow)**
  - Located at the bottom-right corner of the maze
  - Glowing green floor and tall green pillar
  - Reaching it completes the maze and shows your statistics

## Statistics & Tracking

The game tracks and displays:
- **Elapsed Time**: Shown in MM:SS.mmm format
- **Position**: Current cell coordinates (X, Z)
- **Hint Charges**: Remaining hint uses
- **Distance Traveled**: Total units moved
- **Cells Visited**: Number of unique cells explored
- **Coverage**: Percentage of maze explored

Upon completing the maze, you'll see a detailed statistics screen with all your performance metrics!

## Visual Features

- **Dynamic Lighting**: Flashlight follows your view direction, plus ambient moonlight
- **Textured Environment**: Realistic brick walls, textured floors, and ceilings
- **Special Cell Indicators**: Glowing borders and 3D markers for power-ups
- **Smooth Collisions**: AABB collision detection prevents wall clipping
- **Visual Feedback**: On-screen messages for special cell interactions
- **Dark Atmosphere**: Low ambient lighting creates a challenging exploration experience

## Maze Generation

- **Size**: 15x15 cells (exceeds the 10x10 minimum requirement)
- **Algorithm**: Recursive backtracking for guaranteed solvability
- **Randomization**: Each maze is unique when you press 'N' for a new maze
- **Guaranteed Path**: There is always a valid path from start to exit

## Tips & Strategies

1. **Use the Launch Pad** to get a bird's-eye view and plan your route
2. **Watch for the Fake Exit** - it looks identical to the real one but will send you back!
3. **Save your Hints** for when you're truly lost - you only get 3 charges
4. **Speed Boosts** are placed on the main path - follow them for efficiency
5. **Avoid dead ends** - they often contain reset traps
6. **Use the Legend (L key)** to remind yourself of all special cells
7. **Check your position** in the top-left corner to track your progress

## Troubleshooting

### Game won't start
- Ensure all dependencies are installed: `pip install pygame PyOpenGL PyOpenGL_accelerate`
- Check that Python 3.6+ is being used
- Verify texture files are present in the directory or `textures/` folder

### Textures not loading
- Check that PNG files are in the correct location
- Ensure file names match exactly: `brick_project.png`, `floor_texture.png`, `ceiling_texture.png`
- The game will run without textures (using fallback colors) if files are missing

### Performance issues
- Lower the frame rate by modifying `clock.tick(60)` in the `run()` method
- Close other applications to free up system resources

### Mouse controls not working
- Click on the game window to ensure it has focus
- The mouse is captured when the game starts (press ESC to exit)



## Technical Details

- **Graphics API**: OpenGL (via PyOpenGL)
- **Window Library**: Pygame
- **Collision Detection**: Axis-Aligned Bounding Box (AABB)
- **Pathfinding**: Breadth-First Search (BFS) for hint system
- **Maze Algorithm**: Recursive Backtracking
- **Lighting**: OpenGL fixed-function pipeline with spotlights and directional lights


**Enjoy exploring the maze! Good luck finding the exit!**
