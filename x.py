# fix_exact_indent.py
import os

pydub_path = r"C:\Users\G_man\Desktop\FreqAI\radio\Lib\site-packages\pydub\utils.py"

print(f"Opening: {pydub_path}")

with open(pydub_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Find and fix the specific pattern
lines = content.split('\n')
fixed_lines = []

for i, line in enumerate(lines):
    # Check for the pattern: "try:" followed by "import pyaudioop" without proper indentation
    if i < len(lines) - 1 and line.strip() == 'try:' and 'import pyaudioop' in lines[i+1]:
        if not lines[i+1].startswith('    '):  # Not properly indented
            print(f"Found indentation error at line {i+1}")
            # Fix it
            fixed_lines.append(line)
            fixed_lines.append('    import pyaudioop as audioop')
            # Skip the next line since we already added it
            continue
        elif i+2 < len(lines) and lines[i+1].startswith('    import pyaudioop'):
            # Check if except is properly aligned
            if 'except ImportError:' in lines[i+2] and lines[i+2].startswith('    '):
                # Already fixed, just copy
                fixed_lines.append(line)
                continue
    
    fixed_lines.append(line)

# Write back
with open(pydub_path, 'w', encoding='utf-8') as f:
    f.write('\n'.join(fixed_lines))

print("✅ Fixed indentation error!")