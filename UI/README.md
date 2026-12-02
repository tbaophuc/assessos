# OMR Assessment Studio

Run `.\Start-OMR.cmd` from the project root in PowerShell. Open [OMR Assessment Studio](http://127.0.0.1:18608/) and keep the server window open while grading. The launcher builds the React client and serves it with FastAPI on one port. An existing project virtual environment and installed frontend dependencies are required.

For a fresh checkout, run these commands from the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r UI/backend/requirements.txt
npm.cmd ci --prefix UI/frontend
.\Start-OMR.cmd
```

## Share on a trusted local network

Run `ipconfig` on the host and find the Wi-Fi or Ethernet IPv4 address. In PowerShell, run `.\Start-OMR.cmd -ListenAddress YOUR_LAN_IP -Port 18609` from the project root, substituting that address. Send the URL printed by the launcher to the other device on the same network. Keep the host awake and the server window open. The existing localhost dashboard can keep using port 18608. Both instances use the same grading database by default.

Only share with trusted users. The current app lets connected users view saved submissions and edit answer keys without signing in.

## Grade a course

1. Open **Answer key**. Choose a course and exam, or select **New course or exam**. Enter the course name, exam title and sheet format (20 or 40 questions).
2. Define the correct A–D choice for every question. Use **No exam code** for an uncoded exam, or add separate keys for its codes. Select **Save answer keys**. Editing a saved exam creates a new key revision for later batches.
3. Open **Batch grading**. Name the batch, import a folder or images, and confirm the selected sheets and codes. Use **Images already aligned** only for images registered to the matching 1200 × 1700 template. Built-in samples set this automatically.
4. Select **Grade & save**. Results are committed independently. For an interrupted batch, open it in **History**, choose **Resume batch**, and reattach the remaining images (or matching samples).
5. In **History** or **Reports**, select the course, exam and batch. Open a sheet to see the original, annotated image, score and per-question outcomes. Excel, CSV and print/PDF exports use that saved batch. Earlier individual submissions remain accessible under History.

A batch snapshots its answer keys. Existing grades retain their original keys after further edits. SQLite stores exam definitions, batch manifests, original and marked sheets, and scores in `outputs/web_submissions/submissions.db`. When moving the installation, stop the server and copy the entire `outputs/web_submissions` directory, including legacy archives. Set `OMR_WEB_DATA` to a separate directory for isolated acceptance tests.

## Development

Run `.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir UI/backend --reload --port 8000` from the project root. In a second terminal, run `npm.cmd run dev` from `UI/frontend`. Vite proxies `/api` to FastAPI. The root Python test suite covers recognition and grading. The web workspace additionally requires the backend dependencies.

