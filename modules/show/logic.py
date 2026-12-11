# Show logic: the Rehearse / Record state machine.  (Text DAT /project1/show/logic, synced to this file.)
#
#   idle --start()--> countdown --(Countdown seconds)--> running --stop()--> idle
#
# With a chart picked in op.Song, the countdown is a musical count-in (Song › Count-in Bars at the tempo) that
# ends exactly on the downbeat of bar 1, and the song engine follows the form from there. With Chart = none,
# the countdown is Show › Countdown seconds.
#
# `kind` is 'rehearse' or 'record'. Only 'record' writes a take. Space bar = toggle(): start the armed kind,
# or stop whatever is counting down / running. Everyone calls these functions: the parameter pulses
# (actions), the Space key (keys), the panel buttons (buttons) and the per-frame clock (tick).
import datetime
import math
import os


def S():
    return op.Show


# Small jobs to run a few frames later. TD's own delayed run counts TIMELINE frames, so it never fires while the
# timeline is paused (Space in the network editor pauses it) - which once silently stopped takes from starting.
# These run from show/tick instead, every frame no matter what.
_LATER = []


def watchdog(gen=None):
    """Keeps the timeline playing. The show's per-frame tick (and every frame-timed thing) only runs while the
    timeline plays, and Space in the network editor pauses it. Runs on the real clock (delayMilliSeconds), which
    keeps going while paused, and reschedules itself every 250 ms. Start it with watchdog()."""
    if gen is None:
        gen = S().fetch('wd_gen', 0) + 1
        S().store('wd_gen', gen)
    if gen != S().fetch('wd_gen', 0):
        return                                          # an older watchdog: let it end
    if not op('/').time.play:
        op('/').time.play = True
    run("op.Show.op('logic').module.watchdog(%d)" % gen, delayMilliSeconds=250)


def later(fn, frames=1):
    _LATER.append([frames, fn])


def _run_later():
    for job in list(_LATER):
        job[0] -= 1
        if job[0] <= 0:
            _LATER.remove(job)
            try:
                job[1]()
            except Exception as e:
                debug('later job failed: %s' % e)


def E():
    return op.Song.op('engine').module


def PB():
    return op.Show.op('playback').module


def state():
    return S().fetch('state', 'idle')


def kind():
    return S().fetch('kind', S().par.Armed.eval())


# ---------------------------------------------------------------- the audio input's health
# After a take, the ASIO input sometimes stops streaming until audio_in's Active is toggled off and on (Michael,
# 2026-11-30). So: restart it after every take (while idle), and watch the guitar signal - a live input always
# carries a little noise, a stalled one repeats the same samples - restarting it if it freezes.
# NOT at the start of a take: the Focusrite needs several seconds to settle after a restart (the click keeps its
# output running on the same ASIO device), and the first 7-17 s of every take crackled (measured 2026-12-11:
# ~50-200 clicks/s with the restart, none without).
_AUDIO = {'last': None, 'same': 0, 'kicked': -1e9, 'note_until': 0.0}


def kick_audio(note=''):
    a = op.Sources.op('audio_in')
    if a is None:
        return
    a.par.active = False
    later(lambda: setattr(op.Sources.op('audio_in').par, 'active', True), 2)
    _AUDIO['kicked'] = absTime.seconds
    _AUDIO['same'] = 0
    if note:
        _AUDIO['note'], _AUDIO['note_until'] = note, absTime.seconds + 4.0


def _watch_audio():
    g = op.Sources.op('guitar')
    if g is None or g.numChans == 0 or not op.Sources.op('audio_in').par.active.eval():
        return
    ch = g[0]
    fp = (ch[0], ch[len(ch) // 2], ch[len(ch) - 1])
    _AUDIO['same'] = _AUDIO['same'] + 1 if fp == _AUDIO['last'] else 0
    _AUDIO['last'] = fp
    if _AUDIO['same'] > 45 and absTime.seconds - _AUDIO['kicked'] > 10.0:      # ~1.5 s frozen
        kick_audio('audio input stalled: restarted it')


def audio_note():
    return _AUDIO.get('note', '') if absTime.seconds < _AUDIO['note_until'] else ''


def start(k=None):
    s = S()
    if state() != 'idle':
        return
    PB().stop()                                        # starting a take or rehearsal ends playback
    k = k or s.par.Armed.eval()
    s.par.Armed = k
    s.store('kind', k)
    count = E().count_in_seconds()
    if count is None:
        count = max(0, s.par.Countdown.eval())
    s.store('t_go', absTime.seconds + count)           # t_go = downbeat of bar 1
    if S().par.Mode == 'recitation':                   # a recitation starts from its first syllable
        op.Visuals.op('recitation').op('engine').module.reset()
    s.store('state', 'countdown')


def stop():
    s = S()
    if state() == 'running' and kind() == 'record':
        _record(False)
        later(lambda: op.Show.op('playback').module.select_newest(), 30)   # the take just made
        later(kick_audio, 15)                          # (the input could stall after a take)
    s.store('state', 'idle')


def toggle():
    if state() == 'idle' and PB().playing():
        PB().stop()
    elif state() == 'idle':
        start()
    else:
        stop()


def _camera_ok():
    c = op.Sources.op('camera')
    want = hasattr(op.Config.par, 'Recordcamera') and bool(op.Config.par.Recordcamera.eval())
    return want and c is not None and c.width > 32 and not c.errors()


def _take_info(name):
    # Takes/<take>.json: what was played, for the export's title (tune first) and for the log.
    import json
    try:
        ch = op.Song.op('engine').module.song().chart
    except Exception:
        ch = {}
    title, composer = (ch or {}).get('title', ''), (ch or {}).get('composer', '')
    rec = ''
    if S().par.Mode == 'recitation':                   # the export's title is the recitation, its line the author
        R = op.Visuals.op('recitation')
        rec = R.par.Recitation.eval()
        title, composer = R.op('engine').module.title(), R.op('engine').module.author()
    info = {'title': title, 'composer': composer, 'recitation': rec,
            'chart': op.Song.par.Chart.eval(), 'key': op.Song.par.Key.eval(), 'tempo': op.Song.par.Tempo.eval(),
            'meter': op.Song.par.Meter.eval() if hasattr(op.Song.par, 'Meter') else '',
            'mode': S().par.Mode.eval(), 'format': op.Config.par.Preset.eval(),
            'camera': name[:-4] + '_cam.mov' if _camera_ok() else ''}
    try:
        with open(os.path.join(project.folder, name[:-4] + '.json'), 'w', encoding='utf-8') as f:
            json.dump(info, f, indent=1)
    except OSError:
        pass
    return info


def _record(on):
    rec = op.Output.op('recorder')
    crec = op.Output.op('cam_recorder')
    if not on:
        rec.par.record = False
        if crec is not None:
            crec.par.record = False
        return
    folder = os.path.join(project.folder, op.Config.par.Takesfolder.eval())
    os.makedirs(folder, exist_ok=True)
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    mode = S().par.Mode.eval()
    name = '%s/%s_%s_%s.mov' % (op.Config.par.Takesfolder.eval(), stamp, mode, op.Config.par.Preset.eval())
    rec.par.file = name                       # name the take FIRST ...
    S().store('lasttake', name)
    info = _take_info(name)
    cam = info['camera'] and crec is not None
    if cam:
        crec.par.file = info['camera']

    def go():
        op.Output.op('recorder').par.record = True
        if cam:
            op.Output.op('cam_recorder').par.record = True        # same frame as the take
    later(go, 1)                              # ... then start (never overwrites)


def _clock(secs):
    return '%d:%02d' % (int(secs // 60), int(secs % 60))


def tick():
    """Every frame: advance the countdown, drive the song engine, update overlay text (preview only), Status."""
    _run_later()
    if not op('/').time.play:                          # keep the timeline running (Space in the editor pauses it)
        op('/').time.play = True
    s = S()
    st, now = state(), absTime.seconds
    k = kind()
    big, small = '', ''
    if st == 'countdown' and now >= s.fetch('t_go', now):
        s.store('state', 'running')
        s.store('t_start', s.fetch('t_go', now))
        if k == 'record':
            _record(True)
        st = 'running'
    t_rel = None if st == 'idle' else now - s.fetch('t_go', now)     # seconds since bar 1 (negative = count-in)
    p = E().update(t_rel)
    if st == 'running' and p is not None and getattr(p, 'finished', False):    # the ending has rung out
        stop()
        st = 'idle'
    song = E().describe() if E().active() else ''
    if st == 'countdown':
        left = s.fetch('t_go', now) - now
        big = str(p.beats_left) if p is not None else str(int(math.ceil(left)))
        small = ('REC in' if k == 'record' else 'REHEARSE in') + ('   ' + song if song else '')
    if st == 'running':
        t = now - s.fetch('t_start', now)
        small = ('\u25cf REC  ' if k == 'record' else 'REHEARSE  ') + _clock(t)
        if p is not None and not p.counting_in:
            small += '   %s  |  chorus %d  bar %d  |  %s' % (song, p.chorus, p.bar, p.chord.symbol)
        end = E().ending_text() if hasattr(E(), 'ending_text') else ''
        if end:
            small += '   |   ' + end
    if st == 'idle':
        small = 'Space: start %s' % s.par.Armed.eval() + ('   |   ' + song if song else '')
        pb = PB().tick()
        if pb:
            small = pb + '   (Space: stop)'
    ov = op.Output
    ov.op('count_text').par.text = big
    ov.op('status_text').par.text = small
    rec = (k == 'record' and st != 'idle')
    _watch_audio()
    if audio_note():
        small += '   |   ' + audio_note()
    s.store('ui_status', small)                        # the TDlive window header shows it (not the preview)
    s.store('ui_rec', rec)
    ov.op('status_text').par.fontcolorr = 1.0
    ov.op('status_text').par.fontcolorg = 0.35 if rec else 1.0
    ov.op('status_text').par.fontcolorb = 0.35 if rec else 1.0
    lvl = op.Analysis.op('out')['level']
    s.par.Status = '%s | %s | %s | input %3d%% | %s' % (
        st.upper() if st != 'running' else (k.upper()), s.par.Mode.eval(), song or 'no chart',
        int((lvl.eval() if lvl is not None else 0) * 100),
        os.path.basename(s.fetch('lasttake', '')) or 'no takes yet')
