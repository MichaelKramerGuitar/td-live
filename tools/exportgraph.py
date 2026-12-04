"""Export add-ons as an ffmpeg filtergraph (pure Python: tested offline, used by modules/show/export.py).

- Title: the tune's title (and optionally one line, like liner notes) fading in over the opening seconds, left
  aligned, kept inside the safe area that Reels / Shorts cover with their own buttons when the export is 9:16.
- Human: the camera recorded next to the take (Takes/<take>_cam.mov), framed by a layout:
  inset (a small window in a corner), split (visuals above you in 9:16, beside you in 16:9), ghost (you faintly
  behind the visuals, by a screen blend).

Paths inside the graph are relative (title.txt, line.txt, title.ttf, line.ttf): ffmpeg runs in a scratch folder
holding them, which avoids escaping Windows drive letters inside a filtergraph.
"""

LAYOUTS = ('off', 'inset', 'split', 'ghost')
TITLES = ('off', 'title', 'title_line')
PLACES = ('lower', 'upper', 'center')
CORNERS = ('bottom_right', 'bottom_left', 'top_right', 'top_left')


def _even(x):
    return int(round(x / 2.0)) * 2


def fade_alpha(seconds):
    """drawtext alpha: in over 0.4-1.2 s, out over the last 0.8 s of `seconds` (0 = stay to the end)."""
    a_in = "if(lt(t,0.4),0,if(lt(t,1.2),(t-0.4)/0.8,1))"
    if not seconds:
        return a_in
    s = float(seconds)
    return "if(lt(t,%.3f),%s,max(0,(%.3f-t)/0.8))" % (s - 0.8, a_in, s)


SHARE = {'inset': 0.3, 'split': 0.62, 'ghost': 0.25}     # default amount per layout (inset width, visuals' share,
                                                          # ghost opacity)


def visuals_area(w, h, layout, amount=None):
    """Where the visuals sit in the frame (x, y, w, h from the top left), or None when they fill it."""
    if layout != 'split':
        return None
    share = amount if amount else SHARE['split']
    return (0, 0, w, _even(h * share)) if h > w else (0, 0, _even(w * share), h)


TITLE_EM, LINE_EM = 0.56, 0.50     # average character width / font size (Segoe UI bold, light): to fit a box


def title_layout(w, h, place='lower', size=1.0, with_line=False, top_of=None, box=None, chars=(12, 20)):
    """Title geometry in pixels from the top left: font sizes, x, the title's y and the line's y. Shared by the
    export (drawtext) and the TDlive window's preview. `box` (x0, y0, x1, y1): place the title there instead (a
    clear area of the picture, e.g. beside a recitation's neck), its size cut down to fit the box's width for
    `chars` = (title length, line length)."""
    if box:
        x0, y0, x1, y1 = box
        bw = max(10.0, x1 - x0)
        fs_t = max(12, int(round(min(min(w, h) * 0.065 * size, bw / (TITLE_EM * max(1, chars[0]))))))
        fs_l = max(10, int(round(min(fs_t * 0.55, bw / (LINE_EM * max(1, chars[1])))))) if with_line else 0
        gap = int(round(fs_l * 0.55)) if with_line else 0
        block = fs_t + ((gap + fs_l) if with_line else 0)
        ty = int(round(y0 + max(0.0, (y1 - y0) * 0.30 - block / 2)))
        return {'fs_title': fs_t, 'fs_line': fs_l or max(10, int(fs_t * 0.55)), 'x': int(round(x0)), 'y_title': ty,
                'y_line': ty + fs_t + gap}
    ax, ay, aw, ah = top_of or (0, 0, w, h)
    portrait = h > w
    short = min(aw, ah)
    fs_t = max(12, int(round(short * 0.065 * size)))
    fs_l = max(10, int(round(fs_t * 0.55)))
    gap = int(round(fs_l * 0.55))
    block = fs_t + ((gap + fs_l) if with_line else 0)
    mx = ax + int(round(short * 0.07))
    if place == 'upper':
        y0 = ay + int(round(ah * (0.12 if portrait else 0.08)))
    elif place == 'center':
        y0 = ay + int(round((ah - block) / 2))
    else:                                               # lower: above the Reels/Shorts caption area in 9:16
        y0 = ay + ah - block - int(round(ah * (0.24 if portrait and not top_of else 0.09)))
    return {'fs_title': fs_t, 'fs_line': fs_l, 'x': mx, 'y_title': y0, 'y_line': y0 + fs_t + gap}


def title_filters(w, h, place='lower', size=1.0, seconds=6.0, with_line=False, top_of=None, box=None, chars=(12, 20)):
    """drawtext filters (comma-joined) for title.txt (and line.txt). `top_of`: (x, y, w, h) of the visuals'
    area when a layout shares the frame, so the title stays over the visuals. `box`: see title_layout."""
    g = title_layout(w, h, place, size, with_line, top_of, box, chars)
    fs_t, fs_l, mx, y0 = g['fs_title'], g['fs_line'], g['x'], g['y_title']
    alpha = fade_alpha(seconds)
    enable = (":enable='lt(t,%.3f)'" % float(seconds)) if seconds else ''
    common = ("fontcolor=white:shadowcolor=black@0.55:shadowx=%d:shadowy=%d:expansion=none:alpha='%s'%s"
              % (max(1, fs_t // 24), max(1, fs_t // 24), alpha, enable))
    out = ["drawtext=fontfile=title.ttf:textfile=title.txt:fontsize=%d:x=%d:y=%d:%s" % (fs_t, mx, y0, common)]
    if with_line:
        out.append("drawtext=fontfile=line.ttf:textfile=line.txt:fontsize=%d:x=%d:y=%d:%s"
                   % (fs_l, mx, g['y_line'], common))
    return ','.join(out)


def inset_box(w, h, frac, corner='top_right', box=None, cam_aspect=4 / 3.0):
    """The inset camera's frame (x, y, width, height of the picture inside, border b), pixels from the top left.
    `box`: fit it inside this clear area (centred) instead of a corner."""
    m = _even(min(w, h) * 0.05)
    b = max(2, _even(min(w, h) * 0.004))
    iw = _even(min(w, h) * frac)
    if box:
        x0, y0, x1, y1 = box
        iw = _even(min(iw, x1 - x0 - 2 * b, (y1 - y0 - 2 * b) * cam_aspect))
        ih = _even(iw / cam_aspect)
        x = _even(x0 + (x1 - x0 - iw - 2 * b) / 2)
        y = _even(y0 + (y1 - y0 - ih - 2 * b) / 2)
        return x, y, iw, ih, b
    ih = _even(iw / cam_aspect)
    x = (w - m - iw - 2 * b) if 'right' in corner else m
    if 'bottom' in corner:
        y = h - ih - 2 * b - (_even(h * 0.24) if h > w else m)
    else:
        y = _even(h * 0.12) if h > w else m
    return x, y, iw, ih, b


def build(w, h, layout='off', title='off', place='lower', size=1.0, seconds=6.0, corner='bottom_right',
          amount=None, has_camera=False, areas=None, chars=(12, 20)):
    """-> (filter_complex, video label). Input 0 = the take, input 1 = its camera (when used). `areas`
    (dict left / right boxes): the picture's clear areas: the title goes in the left one, the inset in the right."""
    layout = layout if (has_camera and layout in LAYOUTS) else 'off'
    parts = ["[0:v]scale=%d:%d:flags=lanczos,setsar=1[v0]" % (w, h)]
    area = None
    cur = 'v0'
    if layout == 'inset':
        frac = amount if amount else SHARE['inset']
        x, y, iw, ih, b = inset_box(w, h, frac, corner, (areas or {}).get('right'))
        parts.append("[1:v]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,"
                     "pad=iw+%d:ih+%d:%d:%d:color=white@0.7[cam]" % (iw, ih, iw, ih, 2 * b, 2 * b, b, b))
        parts.append("[v0][cam]overlay=x=%d:y=%d:eof_action=pass[v1]" % (x, y))
        cur = 'v1'
    elif layout == 'split':
        share = amount if amount else SHARE['split']     # the visuals' share of the frame
        if h > w:
            hv = _even(h * share)
            hc = h - hv
            parts.append("[v0]crop=%d:%d:0:%d[vt]" % (w, hv, (h - hv) // 2))
            parts.append("[1:v]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1[cb]"
                         % (w, hc, w, hc))
            parts.append("[vt][cb]vstack=inputs=2:shortest=0[v1]")
            area = (0, 0, w, hv)
        else:
            wv = _even(w * share)
            wc = w - wv
            parts.append("[v0]crop=%d:%d:%d:0[vt]" % (wv, h, (w - wv) // 2))
            parts.append("[1:v]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1[cb]"
                         % (wc, h, wc, h))
            parts.append("[vt][cb]hstack=inputs=2:shortest=0[v1]")
            area = (0, 0, wv, h)
        cur = 'v1'
    elif layout == 'ghost':
        op_ = amount if amount else SHARE['ghost']
        parts.append("[v0]format=gbrp[va]")
        parts.append("[1:v]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1,hue=s=0,format=gbrp[cg]"
                     % (w, h, w, h))
        parts.append("[va][cg]blend=all_mode=screen:all_opacity=%.3f:shortest=0:repeatlast=1[v1]" % op_)
        cur = 'v1'
    if title in ('title', 'title_line'):
        parts.append("[%s]%s[v2]" % (cur, title_filters(w, h, place, size, seconds, title == 'title_line', area,
                                                       (areas or {}).get('left'), chars)))
        cur = 'v2'
    parts.append("[%s]format=yuv420p[vout]" % cur)
    return ';'.join(parts), 'vout'
