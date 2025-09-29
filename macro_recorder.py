# macro_recorder.py
import pynput
import time
import json
from pynput import mouse, keyboard

class MacroRecorder:
    def __init__(self):
        self.events = []
        self.recording = False
        self.start_time = None

    def _time_stamp(self):
        return time.time() - self.start_time if self.start_time else 0

    def start(self):
        self.events = []
        self.recording = True
        self.start_time = time.time()

        self.mouse_listener = mouse.Listener(
            on_click=self.on_click,
            on_move=self.on_move,
            on_scroll=self.on_scroll
        )
        self.keyboard_listener = keyboard.Listener(
            on_press=self.on_press
        )

        self.mouse_listener.start()
        self.keyboard_listener.start()

    def stop(self):
        self.recording = False
        if hasattr(self, 'mouse_listener'):
            self.mouse_listener.stop()
        if hasattr(self, 'keyboard_listener'):
            self.keyboard_listener.stop()

    def on_click(self, x, y, button, pressed):
        if not self.recording:
            return
        self.events.append({
            'time': self._time_stamp(),
            'type': 'click',
            'x': x,
            'y': y,
            'button': str(button),
            'pressed': pressed
        })

    def on_move(self, x, y):
        if not self.recording:
            return
        self.events.append({
            'time': self._time_stamp(),
            'type': 'move',
            'x': x,
            'y': y
        })

    def on_scroll(self, x, y, dx, dy):
        if not self.recording:
            return
        self.events.append({
            'time': self._time_stamp(),
            'type': 'scroll',
            'x': x,
            'y': y,
            'dx': dx,
            'dy': dy
        })

    def on_press(self, key):
        if not self.recording:
            return
        try:
            k = key.char
        except AttributeError:
            k = str(key)
        self.events.append({
            'time': self._time_stamp(),
            'type': 'key_press',
            'key': k
        })

    def save(self, filename):
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.events, f, indent=2)
