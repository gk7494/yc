#!/usr/bin/env python3
"""Create realistic field inspection photos."""

from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
import random


def create_field_inspection_photo():
    """Create a realistic field inspection photo."""
    width, height = 1920, 1440
    img = Image.new('RGB', (width, height), color='#8B8B8B')
    draw = ImageDraw.Draw(img)
    
    # Add texture
    for i in range(200):
        x = random.randint(0, width)
        y = random.randint(0, height)
        size = random.randint(30, 150)
        brightness = random.randint(100, 180)
        color = (brightness, brightness, brightness)
        draw.ellipse([x-size//2, y-size//2, x+size//2, y+size//2], 
                     fill=color, outline=None)
    
    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))
    
    # Add lighting
    img_array = np.array(img)
    center_x, center_y = width // 2, height // 2
    for y in range(height):
        for x in range(width):
            dist_x = abs(x - center_x) / (width/2)
            dist_y = abs(y - center_y) / (height/2)
            factor = 1 - dist_x * 0.2 - dist_y * 0.15
            for c in range(3):
                val = int(img_array[y, x, c] * factor)
                val = max(180, min(255, val))
                img_array[y, x, c] = val
    
    img = Image.fromarray(img_array)
    draw = ImageDraw.Draw(img)
    
    # Inspection tag
    tag_x, tag_y = 150, 200
    tag_w, tag_h = 400, 280
    
    draw.rectangle([tag_x+8, tag_y+8, tag_x+tag_w+8, tag_y+tag_h+8], 
                   fill='#2A2A2A', outline=None)
    draw.rectangle([tag_x, tag_y, tag_x+tag_w, tag_y+tag_h], 
                   fill='#F5F5F5', outline='#1A1A1A', width=2)
    draw.rectangle([tag_x, tag_y, tag_x+tag_w, tag_y+70], 
                   fill='#1E40AF', outline='#1A1A1A', width=2)
    
    try:
        font_title = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 24)
        font_label = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 18)
        font_small = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 14)
    except:
        font_title = ImageFont.load_default()
        font_label = ImageFont.load_default()
        font_small = ImageFont.load_default()
    
    draw.text((tag_x+15, tag_y+20), 'INSPECTION TAG', fill='white', font=font_title)
    y_pos = tag_y + 85
    draw.text((tag_x+20, y_pos), 'S/N: SN-2024-ABC-789', fill='black', font=font_label)
    y_pos += 32
    draw.text((tag_x+20, y_pos), 'Model: EQ-2024-XL', fill='black', font=font_label)
    y_pos += 32
    draw.text((tag_x+20, y_pos), 'Date: 11/29/2024', fill='black', font=font_label)
    y_pos += 32
    draw.text((tag_x+20, y_pos), 'Location: Bldg A-3, Floor 5', fill='black', font=font_small)
    
    # Realistic cracks
    crack_points = [(800, 400), (850, 450), (900, 500), (950, 550), 
                    (1000, 600), (1050, 650), (1100, 700)]
    for i in range(len(crack_points)-1):
        x1, y1 = crack_points[i]
        x2, y2 = crack_points[i+1]
        draw.line([(x1, y1), (x2, y2)], fill='#0A0A0A', width=random.randint(2, 5))
    
    branch = [(950, 550), (1000, 500), (1050, 450)]
    for i in range(len(branch)-1):
        x1, y1 = branch[i]
        x2, y2 = branch[i+1]
        draw.line([(x1, y1), (x2, y2)], fill='#0A0A0A', width=3)
    
    # Rust
    rust_colors = ['#8B4513', '#A0522D', '#CD853F', '#B8860B']
    rust_spots = [(1200, 800, 1600, 1200), (300, 600, 600, 900)]
    for spot in rust_spots:
        x1, y1, x2, y2 = spot
        draw.ellipse([x1, y1, x2, y2], fill=random.choice(rust_colors), 
                    outline='#654321', width=3)
        for _ in range(12):
            rx = random.randint(x1, x2)
            ry = random.randint(y1, y2)
            rsize = random.randint(15, 80)
            draw.ellipse([rx-rsize//2, ry-rsize//2, rx+rsize//2, ry+rsize//2],
                        fill=random.choice(rust_colors), outline='#654321', width=2)
    
    # Add noise
    img_array = np.array(img)
    noise = np.random.randint(-8, 8, img_array.shape, dtype=np.int16)
    img_array = np.clip(img_array.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(img_array)
    
    # Vignette
    img_array = np.array(img)
    center_x, center_y = width // 2, height // 2
    max_dist = ((width/2)**2 + (height/2)**2)**0.5
    for y in range(height):
        for x in range(width):
            dist = ((x - center_x)**2 + (y - center_y)**2)**0.5
            factor = 1 - 0.12 * (dist / max_dist)
            for c in range(3):
                img_array[y, x, c] = int(img_array[y, x, c] * factor)
    img = Image.fromarray(img_array)
    
    img.save('field_inspection_photo.jpg', 'JPEG', quality=92)
    print('✅ Created field_inspection_photo.jpg')


def create_pipe_inspection_photo():
    """Create a realistic pipe inspection photo."""
    width, height = 1600, 1200
    img = Image.new('RGB', (width, height), color='#6B6B6B')
    draw = ImageDraw.Draw(img)
    
    # Texture
    for i in range(150):
        x = random.randint(0, width)
        y = random.randint(0, height)
        size = random.randint(40, 120)
        brightness = random.randint(80, 140)
        color = (brightness, brightness, brightness)
        draw.ellipse([x-size//2, y-size//2, x+size//2, y+size//2], 
                     fill=color, outline=None)
    
    img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
    
    # Lighting
    img_array = np.array(img)
    for y in range(height):
        for x in range(width):
            factor = 1 - abs(x - width/2) / (width/2) * 0.3
            for c in range(3):
                val = int(img_array[y, x, c] * factor)
                val = max(160, min(240, val))
                img_array[y, x, c] = val
    img = Image.fromarray(img_array)
    draw = ImageDraw.Draw(img)
    
    # Tag
    tag_x, tag_y = 100, 150
    tag_w, tag_h = 350, 220
    draw.rectangle([tag_x+5, tag_y+5, tag_x+tag_w+5, tag_y+tag_h+5], 
                   fill='#1A1A1A', outline=None)
    draw.rectangle([tag_x, tag_y, tag_x+tag_w, tag_y+tag_h], 
                   fill='#F8F8F8', outline='#000000', width=2)
    draw.rectangle([tag_x, tag_y, tag_x+tag_w, tag_y+55], 
                   fill='#2563EB', outline='#000000', width=2)
    
    try:
        font_title = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 20)
        font_text = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 16)
    except:
        font_title = ImageFont.load_default()
        font_text = ImageFont.load_default()
    
    draw.text((tag_x+12, tag_y+15), 'EQUIPMENT ID', fill='white', font=font_title)
    draw.text((tag_x+15, tag_y+70), 'SN: SN-2024-PRO-456', fill='black', font=font_text)
    draw.text((tag_x+15, tag_y+95), 'Model: PIPE-2024', fill='black', font=font_text)
    draw.text((tag_x+15, tag_y+120), 'Date: 11/29/2024', fill='black', font=font_text)
    
    # Cracks
    cracks = [[(600, 300), (700, 400), (800, 500), (900, 600)],
              [(500, 700), (600, 800), (700, 900)]]
    for crack in cracks:
        for i in range(len(crack)-1):
            x1, y1 = crack[i]
            x2, y2 = crack[i+1]
            draw.line([(x1, y1), (x2, y2)], fill='#000000', width=random.randint(3, 6))
    
    # Rust
    rust_spots = [(1000, 500, 1300, 800), (200, 800, 450, 1100)]
    for spot in rust_spots:
        x1, y1, x2, y2 = spot
        draw.ellipse([x1, y1, x2, y2], fill='#8B4513', outline='#654321', width=4)
        for _ in range(10):
            rx = random.randint(x1, x2)
            ry = random.randint(y1, y2)
            rsize = random.randint(20, 60)
            draw.ellipse([rx-rsize//2, ry-rsize//2, rx+rsize//2, ry+rsize//2],
                        fill='#A0522D', outline='#654321', width=2)
    
    # Noise
    img_array = np.array(img)
    noise = np.random.randint(-10, 10, img_array.shape, dtype=np.int16)
    img_array = np.clip(img_array.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(img_array)
    
    # Vignette
    img_array = np.array(img)
    center_x, center_y = width // 2, height // 2
    max_dist = ((width/2)**2 + (height/2)**2)**0.5
    for y in range(height):
        for x in range(width):
            dist = ((x - center_x)**2 + (y - center_y)**2)**0.5
            factor = 1 - 0.1 * (dist / max_dist)
            for c in range(3):
                img_array[y, x, c] = int(img_array[y, x, c] * factor)
    img = Image.fromarray(img_array)
    
    img.save('pipe_inspection_photo.jpg', 'JPEG', quality=92)
    print('✅ Created pipe_inspection_photo.jpg')


if __name__ == '__main__':
    create_field_inspection_photo()
    create_pipe_inspection_photo()
    print('\n✅ All realistic photos created!')

