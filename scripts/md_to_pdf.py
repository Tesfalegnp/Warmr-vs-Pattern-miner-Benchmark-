#!/usr/bin/env python3
import sys
import re

def convert(md_file, ps_file):
    with open(md_file, "r", encoding="utf-8") as f:
        text = f.read()

    lines = []
    for line in text.splitlines():
        line = line.replace('\t', '    ')
        # simple ASCII conversion
        line = re.sub(r'[^\x20-\x7E]', ' ', line)
        line = line.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
        while len(line) > 100:
            lines.append(line[:100])
            line = "  " + line[100:]
        lines.append(line)

    with open(ps_file, "w", encoding="utf-8") as out:
        out.write("%!PS-Adobe-3.0\n")
        out.write("%%BoundingBox: 0 0 595 842\n")
        
        y = 800
        page = 1
        out.write(f"%%Page: {page} {page}\n")
        out.write("/Courier findfont 8 scalefont setfont\n")
        out.write(f"40 {y} moveto\n")
        
        for l in lines:
            out.write(f"({l}) show\n")
            y -= 10
            if y < 40:
                out.write("showpage\n")
                page += 1
                out.write(f"%%Page: {page} {page}\n")
                out.write("/Courier findfont 8 scalefont setfont\n")
                y = 800
            out.write(f"40 {y} moveto\n")
            
        out.write("showpage\n")
        out.write("%%EOF\n")

if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2])
