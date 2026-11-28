#!/usr/bin/env python3
"""
Simple PostScript to PDF converter using Ghostscript.
Converts markdown/text into PostScript and then runs ps2pdf.
"""
import sys
import os
import subprocess

def text_to_ps(txt_path, ps_path):
    with open(txt_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
        
    with open(ps_path, "w", encoding="utf-8") as out:
        out.write("%!PS-Adobe-3.0\n")
        out.write("%%BoundingBox: 0 0 595 842\n") # A4
        out.write("/Courier findfont 9 scalefont setfont\n")
        
        y = 800
        page = 1
        out.write(f"%%Page: {page} {page}\n")
        out.write(f"50 {y} moveto\n")
        
        for line in lines:
            line_str = line.rstrip("\n\r").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            # truncate long lines
            if len(line_str) > 95:
                line_str = line_str[:95]
            out.write(f"({line_str}) show\n")
            y -= 11
            if y < 40:
                out.write("showpage\n")
                page += 1
                out.write(f"%%Page: {page} {page}\n")
                out.write("/Courier findfont 9 scalefont setfont\n")
                y = 800
            out.write(f"50 {y} moveto\n")
            
        out.write("showpage\n")
        out.write("%%EOF\n")

if __name__ == "__main__":
    src = sys.argv[1]
    ps = "/tmp/report_temp.ps"
    pdf = sys.argv[2]
    text_to_ps(src, ps)
    subprocess.run(["ps2pdf", ps, pdf], check=True)
    print("Generated PDF:", pdf)
