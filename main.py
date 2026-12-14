"""
AI Virtual Whiteboard - Hand Gesture Recognition
Run: python main.py

Controls:
- Index finger only: draw
- Index + middle fingers: move pointer / select toolbar buttons
- Keyboard: C clear, Z undo, S save, E eraser, Q quit
"""

import cv2
import numpy as np
import mediapipe as mp
import time
from datetime import datetime
from pathlib import Path

# --------------------------- CONFIGURATION ---------------------------
CAMERA_INDEX = 0
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
BRUSH_SIZE = 8
ERASER_SIZE = 42
SMOOTHING = 0.35
SAVE_DIR = Path("saved_drawings")
SAVE_DIR.mkdir(exist_ok=True)

# BGR colors
COLORS = [
    ("WHITE", (255, 255, 255)),
    ("RED", (40, 40, 230)),
    ("GREEN", (40, 200, 40)),
    ("BLUE", (230, 100, 30)),
    ("YELLOW", (0, 220, 255)),
    ("PURPLE", (200, 50, 180)),
]
BG = (22, 25, 35)
PANEL = (35, 40, 54)
ACCENT = (0, 210, 255)

# --------------------------- HELPERS --------------------------------
def fingers_up(hand):
    """Return whether index, middle, ring and little fingers are raised."""
    lm = hand.landmark
    result = []
    # For a mirrored selfie image, compare fingertip and PIP y-coordinates.
    for tip, pip in [(8, 6), (12, 10), (16, 14), (20, 18)]:
        result.append(lm[tip].y < lm[pip].y)
    return result

def draw_button(frame, x1, y1, x2, y2, label, active=False, color=None):
    fill = color if color is not None else (65, 75, 95)
    if active:
        fill = (0, 135, 180)
    cv2.rectangle(frame, (x1, y1), (x2, y2), fill, -1, cv2.LINE_AA)
    cv2.rectangle(frame, (x1, y1), (x2, y2), (105, 115, 135), 1, cv2.LINE_AA)
    cv2.putText(frame, label, (x1 + 9, y1 + 27),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)

def save_canvas(canvas):
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = SAVE_DIR / f"whiteboard_{stamp}.png"
    cv2.imwrite(str(path), canvas)
    return path

# --------------------------- MAIN APP --------------------------------
def main():
    global BRUSH_SIZE

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print("ERROR: Webcam not found. Check your camera connection or CAMERA_INDEX.")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

    mp_hands = mp.solutions.hands
    mp_draw = mp.solutions.drawing_utils
    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        model_complexity=1,
        min_detection_confidence=0.65,
        min_tracking_confidence=0.65
    )

    canvas = np.zeros((FRAME_HEIGHT, FRAME_WIDTH, 3), dtype=np.uint8)
    undo_stack = []
    selected_color_name, selected_color = COLORS[1]
    eraser_on = False
    drawing = False
    previous_point = None
    smooth_point = None
    last_action_time = 0
    status_message = "Show your hand to the camera"
    status_until = time.time() + 3

    # Toolbar positions
    toolbar_h = 64
    buttons = []
    x = 14
    for name, color in COLORS:
        buttons.append((x, 10, x + 92, 52, name, color))
        x += 100
    buttons.extend([
        (x + 4, 10, x + 92, 52, "ERASER", None),
        (x + 102, 10, x + 190, 52, "UNDO", None),
        (x + 200, 10, x + 288, 52, "CLEAR", None),
        (x + 298, 10, x + 386, 52, "SAVE", None),
    ])

    print("AI Virtual Whiteboard started.")
    print("Index finger = draw | Index + middle = pointer/select")
    print("Keyboard: C clear | Z undo | S save | E eraser | Q quit")

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                print("ERROR: Could not read webcam frame.")
                break

            frame = cv2.flip(frame, 1)
            frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = hands.process(rgb)

            # Dark toolbar background
            cv2.rectangle(frame, (0, 0), (FRAME_WIDTH, toolbar_h), PANEL, -1)

            # Draw toolbar buttons
            for x1, y1, x2, y2, label, color in buttons:
                active = (
                    (label == selected_color_name) or
                    (label == "ERASER" and eraser_on)
                )
                draw_button(frame, x1, y1, x2, y2, label, active, color)

            hand_found = False
            if result.multi_hand_landmarks:
                hand_found = True
                hand = result.multi_hand_landmarks[0]
                mp_draw.draw_landmarks(
                    frame, hand, mp_hands.HAND_CONNECTIONS,
                    mp_draw.DrawingSpec(color=(90, 220, 255), thickness=2, circle_radius=2),
                    mp_draw.DrawingSpec(color=(80, 180, 100), thickness=2)
                )

                lm = hand.landmark
                raw_x = int(lm[8].x * FRAME_WIDTH)
                raw_y = int(lm[8].y * FRAME_HEIGHT)
                if smooth_point is None:
                    smooth_point = (raw_x, raw_y)
                else:
                    smooth_point = (
                        int(SMOOTHING * raw_x + (1 - SMOOTHING) * smooth_point[0]),
                        int(SMOOTHING * raw_y + (1 - SMOOTHING) * smooth_point[1])
                    )
                px, py = smooth_point

                raised = fingers_up(hand)
                index_up = raised[0]
                middle_up = raised[1]
                ring_up = raised[2]
                little_up = raised[3]

                # Two fingers raised: pointer mode and toolbar selection
                if index_up and middle_up:
                    drawing = False
                    previous_point = None
                    cv2.circle(frame, (px, py), 12, ACCENT, 2, cv2.LINE_AA)
                    if py < toolbar_h:
                        now = time.time()
                        if now - last_action_time > 0.55:
                            for x1, y1, x2, y2, label, color in buttons:
                                if x1 <= px <= x2 and y1 <= py <= y2:
                                    if label in [c[0] for c in COLORS]:
                                        selected_color_name = label
                                        selected_color = next(c[1] for c in COLORS if c[0] == label)
                                        eraser_on = False
                                        status_message = f"{label.title()} color selected"
                                    elif label == "ERASER":
                                        eraser_on = True
                                        status_message = "Eraser enabled"
                                    elif label == "UNDO" and undo_stack:
                                        canvas = undo_stack.pop()
                                        status_message = "Last action undone"
                                    elif label == "CLEAR":
                                        undo_stack.append(canvas.copy())
                                        canvas[:] = 0
                                        status_message = "Canvas cleared"
                                    elif label == "SAVE":
                                        saved = save_canvas(canvas)
                                        status_message = f"Saved: {saved.name}"
                                    status_until = time.time() + 2
                                    last_action_time = now
                                    break

                # Index finger only: draw on canvas (below toolbar)
                elif index_up and not middle_up:
                    if py > toolbar_h:
                        if not drawing:
                            undo_stack.append(canvas.copy())
                            if len(undo_stack) > 15:
                                undo_stack.pop(0)
                        drawing = True
                        point = (px, py)
                        color = (0, 0, 0) if eraser_on else selected_color
                        thickness = ERASER_SIZE if eraser_on else BRUSH_SIZE
                        if previous_point is not None:
                            cv2.line(canvas, previous_point, point, color, thickness, cv2.LINE_AA)
                        else:
                            cv2.circle(canvas, point, max(2, thickness // 2), color, -1, cv2.LINE_AA)
                        previous_point = point
                    else:
                        drawing = False
                        previous_point = None
                else:
                    drawing = False
                    previous_point = None

                # Cursor status
                cv2.circle(frame, (px, py), 5, (255, 255, 255), -1, cv2.LINE_AA)
            else:
                drawing = False
                previous_point = None
                smooth_point = None

            # Composite drawing canvas over webcam
            gray = cv2.cvtColor(canvas, cv2.COLOR_BGR2GRAY)
            _, mask = cv2.threshold(gray, 1, 255, cv2.THRESH_BINARY)
            inverse = cv2.bitwise_not(mask)
            frame_bg = cv2.bitwise_and(frame, frame, mask=inverse)
            canvas_fg = cv2.bitwise_and(canvas, canvas, mask=mask)
            output = cv2.add(frame_bg, canvas_fg)

            # Bottom information panel
            cv2.rectangle(output, (0, FRAME_HEIGHT - 42), (FRAME_WIDTH, FRAME_HEIGHT), PANEL, -1)
            mode = "ERASER" if eraser_on else f"DRAW: {selected_color_name}"
            cv2.putText(output, f"MODE: {mode}", (16, FRAME_HEIGHT - 14),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (235, 240, 250), 1, cv2.LINE_AA)
            cv2.putText(output, "2 fingers: toolbar  |  1 finger: draw  |  C: clear  Z: undo  S: save  Q: quit",
                        (300, FRAME_HEIGHT - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.48,
                        (200, 210, 225), 1, cv2.LINE_AA)

            if time.time() < status_until:
                cv2.putText(output, status_message, (FRAME_WIDTH - 360, FRAME_HEIGHT - 58),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 230, 255), 1, cv2.LINE_AA)

            cv2.imshow("AI Virtual Whiteboard", output)
            key = cv2.waitKey(1) & 0xFF

            if key == ord('q') or key == 27:
                break
            elif key == ord('c'):
                undo_stack.append(canvas.copy())
                canvas[:] = 0
                status_message = "Canvas cleared"
                status_until = time.time() + 2
            elif key == ord('z'):
                if undo_stack:
                    canvas = undo_stack.pop()
                    status_message = "Last action undone"
                    status_until = time.time() + 2
            elif key == ord('s'):
                saved = save_canvas(canvas)
                status_message = f"Saved: {saved.name}"
                status_until = time.time() + 2
            elif key == ord('e'):
                eraser_on = not eraser_on
                status_message = "Eraser enabled" if eraser_on else "Drawing enabled"
                status_until = time.time() + 2

    finally:
        cap.release()
        hands.close()
        cv2.destroyAllWindows()
        print("Whiteboard closed.")

if __name__ == "__main__":
    main()
