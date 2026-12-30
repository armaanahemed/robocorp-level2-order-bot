"""Sema4.ai (Robocorp) Automation Certification Level II: Robot Order Bot.

Downloads robot orders from RobotSpareBin Industries, submits each order in
Chromium with resilient error recovery, captures a screenshot of each robot
preview, embeds the screenshot into its PDF receipt, and archives all PDF
receipts into ``output/receipts.zip``.
"""

from pathlib import Path

from robocorp import browser
from robocorp.tasks import task
from RPA.Archive import Archive
from RPA.HTTP import HTTP
from RPA.PDF import PDF
from RPA.Tables import Tables

ORDER_URL = "https://robotsparebinindustries.com/#/robot-order"
ORDERS_CSV_URL = "https://robotsparebinindustries.com/orders.csv"
OUTPUT_DIR = Path("output")
RECEIPTS_DIR = OUTPUT_DIR / "receipts"
SCREENSHOTS_DIR = OUTPUT_DIR / "screenshots"
RECEIPTS_ZIP = OUTPUT_DIR / "receipts.zip"
ORDERS_CSV_PATH = Path("orders.csv")
MAX_ORDER_RETRIES = 10


@task
def order_robots_from_robotsparebin() -> None:
    """Orders robots from RobotSpareBin Industries Inc.

    Saves each order HTML receipt as a PDF file, embeds the screenshot of the
    ordered robot preview into the PDF receipt, and creates a ZIP archive of
    all receipt PDFs.
    """
    RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    browser.configure(slowmo=0, headless=True)

    orders = get_orders()
    open_robot_order_website()

    for row in orders:
        close_annoying_modal()
        fill_the_form(row)
        preview_robot()
        submit_order()

        order_number = str(row["Order number"]).strip()
        pdf_file = store_receipt_as_pdf(order_number)
        screenshot_file = screenshot_robot(order_number)
        embed_screenshot_to_receipt(screenshot_file, pdf_file)

        order_another_robot()

    archive_receipts()


def open_robot_order_website() -> None:
    """Navigates to the RobotSpareBin Industries robot order page."""
    browser.goto(ORDER_URL)


def get_orders():
    """Downloads the orders CSV file and returns it as an RPA table."""
    http = HTTP()
    http.download(url=ORDERS_CSV_URL, target_file=str(ORDERS_CSV_PATH), overwrite=True)
    tables = Tables()
    return tables.read_table_from_csv(str(ORDERS_CSV_PATH), header=True)


def close_annoying_modal() -> None:
    """Dismisses the 'Give up your constitutional rights' modal popup."""
    page = browser.page()
    ok_button = page.locator("button:text('OK')")
    ok_button.wait_for(state="visible")
    ok_button.click()


def fill_the_form(order: dict) -> None:
    """Fills out the robot order form fields for a single order row."""
    page = browser.page()
    page.select_option("#head", str(order["Head"]))
    page.click(f"#id-body-{order['Body']}")
    page.fill(
        'input[placeholder="Enter the part number for the legs"]',
        str(order["Legs"]),
    )
    page.fill("#address", str(order["Address"]))


def preview_robot() -> None:
    """Clicks Preview and waits until the robot preview image is visible."""
    page = browser.page()
    page.click("#preview")
    page.locator("#robot-preview-image").wait_for(state="visible")


def submit_order() -> None:
    """Submits the order, retrying up to MAX_ORDER_RETRIES on server errors."""
    page = browser.page()
    receipt = page.locator("#receipt")

    for attempt in range(1, MAX_ORDER_RETRIES + 1):
        page.click("#order")
        try:
            receipt.wait_for(state="visible", timeout=3000)
            return
        except Exception:
            if attempt == MAX_ORDER_RETRIES:
                raise RuntimeError(
                    f"Order submission failed after {MAX_ORDER_RETRIES} attempts."
                )


def store_receipt_as_pdf(order_number: str) -> Path:
    """Exports the #receipt element HTML to a PDF file and returns its path."""
    page = browser.page()
    receipt_html = page.locator("#receipt").inner_html()
    pdf_path = RECEIPTS_DIR / f"receipt_{order_number}.pdf"

    pdf = PDF()
    pdf.html_to_pdf(receipt_html, str(pdf_path))
    return pdf_path


def screenshot_robot(order_number: str) -> Path:
    """Captures a screenshot of the #robot-preview-image element."""
    page = browser.page()
    screenshot_path = SCREENSHOTS_DIR / f"robot_{order_number}.png"
    page.locator("#robot-preview-image").screenshot(path=str(screenshot_path))
    return screenshot_path


def embed_screenshot_to_receipt(screenshot: Path, pdf_file: Path) -> None:
    """Appends the robot preview screenshot to the matching receipt PDF."""
    pdf = PDF()
    pdf.add_files_to_pdf(
        files=[str(screenshot)],
        target_document=str(pdf_file),
        append=True,
    )


def order_another_robot() -> None:
    """Clicks the 'Order another robot' button to reset the form."""
    page = browser.page()
    page.click("#order-another")


def archive_receipts() -> None:
    """Archives all generated PDF receipts into output/receipts.zip."""
    lib = Archive()
    lib.archive_folder_with_zip(
        folder=str(RECEIPTS_DIR),
        archive_name=str(RECEIPTS_ZIP),
        include="*.pdf",
    )
