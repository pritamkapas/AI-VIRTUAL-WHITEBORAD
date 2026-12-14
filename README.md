# AI Virtual Whiteboard Using Hand Gesture Recognition

A Python computer-vision project that lets a user draw on a live webcam view using hand gestures.

## Features
- Real-time hand tracking with MediaPipe
- Draw using only the index finger
- Use index + middle fingers to point at and select toolbar buttons
- Multiple colors
- Eraser
- Undo
- Clear canvas
- Save drawings as PNG files
- Keyboard shortcuts

## Recommended setup
Use **Python 3.11 (64-bit)** on Windows for the smoothest installation experience.

## Setup in VS Code (Windows)

1. Extract the ZIP file.
2. Open the `AI_Virtual_Whiteboard` folder in VS Code.
3. Open Terminal > New Terminal.
4. Create a virtual environment:

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use Command Prompt terminal and run:
   ` .venv\Scripts\activate.bat `

5. Upgrade pip and install packages:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

6. Run:

   ```powershell
   python main.py
   ```

Allow camera access if Windows asks.

## Gestures
- **Index finger raised alone:** draw on the whiteboard.
- **Index + middle fingers raised:** move the pointer. Move it over a toolbar button to select it.
- Lower the fingers to stop drawing.

## Keyboard shortcuts
- `C` - Clear canvas
- `Z` - Undo last drawing action
- `S` - Save drawing
- `E` - Toggle eraser
- `Q` or `Esc` - Quit

Saved PNG files are placed in `saved_drawings/`.

## Troubleshooting
- **Camera not opening:** close Zoom/Teams/Camera app and try again. If you have another webcam, change `CAMERA_INDEX = 0` to `1` in `main.py`.
- **MediaPipe installation fails:** confirm that VS Code is using Python 3.11 64-bit, then recreate the virtual environment and reinstall requirements.
- **PowerShell activation blocked:** use the Command Prompt terminal and activate with `.venv\Scripts\activate.bat`.
- **Black camera window:** check Windows Settings > Privacy & security > Camera and allow desktop apps to access the camera.

## Project modules for viva
- OpenCV: webcam capture, image display, drawing and image composition.
- MediaPipe Hands: hand landmark detection and tracking.
- NumPy: stores the drawing canvas as an image array.
- Python functions: organize the application into reusable tasks.
