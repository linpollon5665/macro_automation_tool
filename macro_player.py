# macro_player.py
import time
import json
import pyautogui
import pynput.keyboard

class MacroPlayer:
    def __init__(self):
        self.events = []
        self.speed = 1.0  # 播放速度倍率
        self.controller = pynput.keyboard.Controller()

    def load(self, filename):
        with open(filename, 'r', encoding='utf-8') as f:
            self.events = json.load(f)

    def set_speed(self, speed):
        self.speed = speed if speed > 0 else 1.0

    def play(self, progress_callback=None, stop_flag=lambda: False, pause_flag=None):
        if not self.events:
            print("No macro loaded!")
            return

        start_time = time.time()
        total_duration = self.events[-1]['time']
        current_index = 0

        while current_index < len(self.events):
            if stop_flag():
                print("播放中止")
                break

            # 若有 pause_flag，且未 set，表示要暫停
            if pause_flag:
                while not pause_flag.is_set():
                    time.sleep(0.1)
                    if stop_flag():
                        print("播放中止")
                        return

            event = self.events[current_index]
            elapsed = (time.time() - start_time) * self.speed
            wait = (event['time'] / self.speed) - elapsed
            if wait > 0:
                time.sleep(wait)

            if event['type'] == 'move':
                pyautogui.moveTo(event['x'], event['y'])
            elif event['type'] == 'click':
                btn = event['button'].split('.')[-1]
                if event['pressed']:
                    pyautogui.mouseDown(event['x'], event['y'], button=btn)
                else:
                    pyautogui.mouseUp(event['x'], event['y'], button=btn)
            elif event['type'] == 'scroll':
                pyautogui.scroll(event['dy'], event['x'], event['y'])
            elif event['type'] == 'key_press':
                try:
                    self.controller.press(event['key'])
                    self.controller.release(event['key'])
                except:
                    pass

            if progress_callback and total_duration > 0:
                progress_callback(event['time'] / total_duration)

            current_index += 1
