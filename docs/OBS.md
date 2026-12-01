# TDlive into OBS (streams, talk-style videos, local recording)

TDlive makes the polished posts itself (Record, then Export with TITLE / HUMAN). OBS is for the looser things: a
live stream, or a talk-style video where you explain the imagery and then play. OBS gets TDlive's visuals as one
layer; your camera, a mic and text are other layers you arrange in OBS.

## The link: NDI (tested on this laptop, 2026-12-01)

TDlive window › **SHARE = NDI** sends the visuals *and the guitar* (sender name "TDlive", Show › Stage page).
Spout, the usual zero-copy link, can't share the texture on this laptop's GPU (TouchDesigner reports it), so NDI.

One-time setup in OBS:
1. Install the **NDI 6 Runtime** (from ndi.video, or `winget install --exact --id NDI.NDIRuntime`), then reboot.
2. Install **DistroAV** (the OBS NDI plugin, formerly obs-ndi): the Windows installer from its GitHub Releases page
   (github.com/DistroAV/DistroAV). It needs a recent OBS (31.1 or newer).
3. In OBS: Sources › + › **NDI Source** › pick `... (TDlive)`. Bandwidth: Highest.

No plugin at all: OBS **Window Capture** of the "TDlive stage" window (STAGE = Open) works too, at the window's size.

## A first scene for talk-style videos

- *TDlive* (NDI Source): full frame, or most of it.
- *Camera* (Video Capture Device: the C920). Note: TouchDesigner is already using the C920; Windows usually lets
  only one program have it. Turn TDlive's camera off (Config › Devices › Camera blank) when OBS should have it, or
  use a second camera / your phone (e.g. via OBS's phone apps).
- *Mic* (Audio Input Capture: a Focusrite input with a mic on it).
- *Title*: a Text source, or leave titles to TDlive's export.

For 9:16 in OBS: Settings › Video › Base and Output resolution 1080x1920.

## Recording vs streaming

- Recording locally: Settings › Output › Recording: MP4 or MKV (MKV survives a crash; Remux to MP4 after).
- Streaming: Settings › Stream (YouTube: sign in). Start with a private / unlisted test stream.

## Licence note

TouchDesigner Non-Commercial caps the output at 1280 px on the long side; NDI carries that. Paid work needs the
Commercial licence (see the project's audience strategy, 8b).
