# Robocorp Level II Order Bot

Automated robot built for the **Sema4.ai (Robocorp) Automation Certification Level II: Build a Robot (Python)**.

The robot reads robot orders from RobotSpareBin Industries, submits each order in Chromium with automatic retry recovery for transient server errors, saves each receipt as a PDF with the matching robot preview screenshot embedded, and packages all receipts into a single ZIP archive.

## Project Structure

```text
robocorp-level2-order-bot/
├── tasks.py        # Main robot task and helper functions
├── robot.yaml      # Robocorp / Sema4.ai task configuration
├── conda.yaml      # Conda and pip dependency specification
├── README.md       # Project documentation
└── .gitignore      # Excludes output/, orders.csv, and local environments
```

## Workflow

1. **Download Orders**: Fetches `https://robotsparebinindustries.com/orders.csv` (`overwrite=True`) using `RPA.HTTP` and parses it with `RPA.Tables`.
2. **Open Portal**: Launches Chromium via `robocorp-browser` and navigates to `https://robotsparebinindustries.com/#/robot-order`.
3. **Process Each Order**:
   - Dismisses the modal popup by clicking **OK**.
   - Selects the **Head** dropdown (`#head`), selects the **Body** radio button (`#id-body-<n>`), fills **Legs** using the resilient locator `input[placeholder="Enter the part number for the legs"]`, and fills **Shipping Address** (`#address`).
   - Clicks **Preview** and waits for `#robot-preview-image` to become visible.
   - Clicks **Order** inside a retry loop (up to 10 attempts) until `#receipt` appears.
   - Exports `#receipt` HTML to `output/receipts/receipt_<order_number>.pdf` using `RPA.PDF`.
   - Captures a screenshot of `#robot-preview-image` to `output/screenshots/robot_<order_number>.png`.
   - Embeds the robot screenshot into the matching receipt PDF.
   - Clicks **Order another robot** (`#order-another`) to prepare the next order.
4. **Archive Receipts**: Zips all PDF files from `output/receipts/` into `output/receipts.zip` using `RPA.Archive`.

## Dependencies

- `robocorp-tasks`
- `robocorp-browser`
- `rpaframework` (`RPA.HTTP`, `RPA.Tables`, `RPA.PDF`, `RPA.Archive`)

## How to Run

### Option 1: Using RCC / Sema4.ai (Recommended)

```bash
rcc run
```

### Option 2: Using a Local Python Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install robocorp-tasks robocorp-browser rpaframework
python -m robocorp.tasks run tasks.py
```

## Output

All runtime artifacts are written to `output/` (gitignored):

- `output/receipts/receipt_<order_number>.pdf` — Individual order receipts with embedded robot screenshots
- `output/screenshots/robot_<order_number>.png` — Captured robot preview images
- `output/receipts.zip` — Archive containing all 20 receipt PDFs
- `output/log.html` — Robocorp execution log
