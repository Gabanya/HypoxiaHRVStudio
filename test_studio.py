"""Offline integration check. Run with the local Python and FFmpeg on PATH."""
import datetime as dt
import math
import os
from pathlib import Path
import subprocess
import tempfile
import time
from unittest.mock import patch

base = Path(__file__).resolve().parent
data = base / ".test-data"
if base.name.casefold() == "stable" or data.resolve() != data or not __debug__:
    raise RuntimeError("Requires isolated Development storage and assertions")
data.mkdir(exist_ok=True)


def packets():
    start = dt.datetime.now() - dt.timedelta(seconds=300)
    for sec in range(301):
        raw = bytearray([255, 170, 0, 88 if sec < 10 else 97, 60] + [0]*11)
        for i in range(sec*200, sec*200+200):
            t = i/200
            y = round(120+60*math.sin(2*math.pi*t+0.6*math.sin(0.2*math.pi*t)))
            raw.extend([255, 187, i%256, 0, y, 0])
        yield (start+dt.timedelta(seconds=sec)).isoformat(), bytes(raw)


def run(folder):
    import storage
    assert storage.ROOT == folder
    for name in (None, "../escape", 42, ""):
        assert storage.development_folder({"development": name}) == folder/"measurements"
    import studio as s
    import reporting
    import baseline_store
    from unittest.mock import Mock
    from types import SimpleNamespace
    from unittest.mock import AsyncMock, MagicMock
    s.BleakScanner = Mock(discover=AsyncMock(return_value=[SimpleNamespace(name="Airvana mock")]))
    client = Mock(is_connected=True)
    client.stop_notify = AsyncMock()
    async def notify(uuid, receive):
        receive(None, bytes([255,170,0,97,60]+[0]*11+[255]))
        app.stop.set()
    client.start_notify = notify
    s.BleakClient = MagicMock()
    s.BleakClient.return_value.__aenter__.return_value = client
    s.messagebox.showinfo = Mock()
    s.messagebox.showerror = s.messagebox.showwarning = Mock(side_effect=AssertionError("GUI error"))
    root = s.tk.Tk()
    root.withdraw()
    errors = []
    root.report_callback_exception = lambda *exc: errors.append(exc)
    app = s.Studio(root)
    root.update()
    assert not errors and app.audio_ok
    app.worker()
    app.poll()
    assert app.vitals[-1][1:] == (97,60) and app.status.get() == "Disconnected"
    client.stop_notify.assert_awaited_once()
    app.stop.clear()
    app.busy = True
    app.status.set("Connected")
    app.set_baseline()
    frames = list(packets())
    for frame in frames:
        app.q.put(("data", frame))
    app.poll()
    app.baseline_run -= 300
    app.baseline_tick()
    assert baseline_store.load() == app.personal and app.personal
    assert len(list(storage.DIRECTORY.glob("*.csv"))) == 1
    print("GUI and accelerated 300s baseline OK")
    app.start_session()
    assert app.record
    for frame in frames:
        app.q.put(("data", frame))
    app.poll()
    app.update_history()
    app.future.result(timeout=15)
    app.refresh_once()
    app.canvas.draw()
    assert app.metrics["SpO2 %"].get() == "97.0"
    assert app.metrics["Pulse bpm"].get() == "60.0"
    assert app.t90 == 10 and app.decoder.gaps == 0
    assert 59 < app.results["mean_hr"] < 61
    assert math.isclose(app.results["rmssd"], 26.48193919, abs_tol=.00001)
    assert math.isclose(app.results["coherence"], 99.83751182, abs_tol=.00001)
    assert app.metrics["Coherence /100"].get() != "--"
    before = list(app.samples)
    with patch.object(app, "refresh_reporting"):
        app.end_session()
    assert not app.record
    app.busy = False
    csv = next(storage.MEASUREMENTS.glob("*.csv"))
    with patch.object(s.filedialog, "askopenfilename", return_value=str(csv)):
        app.load()
    assert app.replay and list(app.samples) == before
    html = reporting.archive_report(csv)
    assert "Plotly.newPlot" in html.read_text("utf8")
    rows, bad = reporting.scan(csv.parent)
    assert not bad and rows[0]["complete"] and rows[0]["hypoxia"] == 10
    dates = [dt.date.today()-dt.timedelta(days=n) for n in (0, 1, 6, 7, 29, 30)]
    app.show_reporting(([dict(rows[0], id=d.isoformat(), duration=60, hypoxia=12, coherence=30)
                         for d in dates], []))
    for (meta, metrics), days, count in zip(app.period_labels, (1,7,30), (1,3,5)):
        assert meta["text"].startswith(f"{count} sessions")
        for (total, avg), unit in zip(metrics, (1,.2,.5)):
            assert total["text"] == f"{count*unit:.2f} min"
            assert avg["text"] == f"{count*unit/days:.2f} min/day"
    print("BLE queue, metrics, CSV replay, HTML and periods OK")
    audio = folder/"silence.mp3"
    subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","anullsrc","-t","4",str(audio)], check=True)
    with patch.object(s.filedialog, "askopenfilename", return_value=str(audio)):
        app.open_audio()
    app.loop.set(True)
    app.play()
    assert app.audio_duration > 3 and s.pygame.mixer.music.get_busy()
    app.pause()
    assert app.audio_state == "paused"
    app.seek.set(1)
    app.seek_audio()
    app.play()
    assert app.audio_position() >= .9
    app.audio_stop()
    assert not s.pygame.mixer.music.get_busy()
    app.click.set(True)
    app.cue.set(False)
    app.start_guide()
    time.sleep(.035)
    app.guide_tick()
    assert app.lastphase == (0,0) and s.pygame.mixer.get_busy()
    app.stop_guide()
    assert app.guide is None
    root.after(0, app.close)
    root.mainloop()
    s.pygame.mixer.quit()
    assert not errors, errors
    print("Silent MP3, metronome, guide and close OK")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=data) as temp:
        os.environ.update(STUDIO_TEST_RUN=Path(temp).name, SDL_AUDIODRIVER="dummy")
        run(Path(temp))
