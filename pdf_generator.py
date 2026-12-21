import os
import qrcode
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def _draw_wrapped_text(c, text: str, x: float, y: float, max_width: float, line_height: float, font_name="Helvetica", font_size=9.5):
    c.setFont(font_name, font_size)
    words = text.split(" ")
    line = ""
    for word in words:
        test_line = f"{line} {word}".strip()
        if c.stringWidth(test_line, font_name, font_size) <= max_width:
            line = test_line
        else:
            c.drawString(x, y, line)
            y -= line_height
            line = word
    if line:
        c.drawString(x, y, line)
        y -= line_height
    return y


def generate_consolidated_demand_notice(notice_data: dict, output_pdf_path: str) -> str:
    """
    Generates an official Halmashauri ya Jiji Arusha 7-Day Consolidated Demand Notice PDF
    with official emblems, Swahili statutory notice, itemized Feet table (L x W x QTY x SIDE),
    prior-year arrears, photographic evidence appendix, and TAUSI payment guide.
    """
    c = canvas.Canvas(output_pdf_path, pagesize=A4)
    width, height = A4

    coat_path = "assets/tz_coat_of_arms.png"
    city_logo_path = "assets/arusha_city_logo.png"

    # 1. Official Government & Arusha City Council Letterhead
    top_y = height - 14 * mm
    if os.path.exists(coat_path):
        c.drawImage(coat_path, 16 * mm, top_y - 22 * mm, width=22 *
                    mm, height=22 * mm, preserveAspectRatio=True, mask="auto")
    if os.path.exists(city_logo_path):
        c.drawImage(city_logo_path, width - 38 * mm, top_y - 22 * mm,
                    width=22 * mm, height=22 * mm, preserveAspectRatio=True, mask="auto")

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(width / 2, top_y - 4 * mm,
                        "JAMHURI YA MUUNGANO WA TANZANIA")
    c.setFont("Helvetica-Bold", 10)
    c.drawCentredString(width / 2, top_y - 9.5 * mm, "OFISI YA WAZIRI MKUU")
    c.drawCentredString(width / 2, top_y - 14.5 * mm,
                        "TAWALA ZA MIKOA NA SERIKALI ZA MITAA")
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(width / 2, top_y - 20.5 * mm,
                        "HALMASHAURI YA JIJI ARUSHA")

    c.setLineWidth(1.2)
    c.line(16 * mm, top_y - 25 * mm, width - 16 * mm, top_y - 25 * mm)

    # 2. Reference Number & Date
    y = top_y - 31 * mm
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(
        16 * mm, y, f"Unapojibu tafadhali taja: {notice_data['reference_number']}")
    c.drawRightString(width - 16 * mm, y,
                      f"Tarehe: {notice_data['issued_date']}")

    # 3. Recipient Address Block
    y -= 9 * mm
    c.setFont("Helvetica-Bold", 10)
    c.drawString(16 * mm, y, "MENEJA / MMILIKI,")
    y -= 5 * mm
    c.drawString(16 * mm, y, notice_data["company_name"].upper())
    y -= 5 * mm
    c.drawString(
        16 * mm, y, f"{notice_data.get('postal_address', 'ARUSHA').upper()}  |  SIMU: {notice_data['phone_number']}")
    if notice_data.get("tin_number") or notice_data.get("nida_number"):
        y -= 4.5 * mm
        c.setFont("Helvetica", 9)
        c.drawString(
            16 * mm, y, f"TIN: {notice_data.get('tin_number') or 'N/A'}   |   NIDA: {notice_data.get('nida_number') or 'N/A'}")

    # 4. Subject Line (YAH)
    y -= 9 * mm
    total_payable = float(notice_data["total_payable_tzs"])
    fy = notice_data.get("financial_year", "2026/2027")
    subject_text = (
        f"YAH: NOTISI YA KULIPA ADA YA USHURU WA MABANGO/MATANGAZO KIASI CHA "
        f"TSH {total_payable:,.0f}/= KWA MWAKA WA FEDHA {fy}"
    )
    y = _draw_wrapped_text(c, subject_text, 16 * mm, y,
                           width - 32 * mm, 5 * mm, "Helvetica-Bold", 10)

    # 5. Official Swahili Statutory Legal Paragraphs
    y -= 2 * mm
    c.setFont("Helvetica", 9.5)
    c.drawString(16 * mm, y, "Tafadhali husika na somo hapo juu.")
    y -= 5.5 * mm

    para1 = (
        "Kwa mujibu wa Kifungu cha 34(1) cha Sheria ya Fedha za Serikali za Mitaa, Sura ya 290 "
        "(The Local Government Finances Act, Cap. 290), kama kilivyofanyiwa marekebisho na Sheria ya Fedha "
        "ya Mwaka 2026 (Sheria Na. 2 ya 2026), kikisomwa pamoja na Kanuni za Fedha za Serikali za Mitaa kuhusu "
        "ada za mabango ya matangazo (Tangazo la Serikali Na. 448M la mwaka 2023), Halmashauri ina wajibu wa "
        "kukusanya na kutoa hesabu ya mapato yatokanayo na matangazo kupitia mabango, mabango ya matangazo na hoardings."
    )
    y = _draw_wrapped_text(c, para1, 16 * mm, y, width -
                           32 * mm, 4.4 * mm, "Helvetica", 9)

    y -= 1.5 * mm
    para2 = (
        f"Kwa kuwa Kampuni/Biashara yako ni miongoni mwa wamiliki wenye mabango ya matangazo ndani ya "
        f"Halmashauri ya Jiji la Arusha, unatakiwa kulipa jumla ya ushuru unaodaiwa wa Shilingi za Kitanzania "
        f"{total_payable:,.0f}/= (TSHS {total_payable:,.0f}/=) ndani ya siku saba (7) kuanzia tarehe ya kupokea "
        f"barua hii (kabla ya tarehe {notice_data['due_date']})."
    )
    y = _draw_wrapped_text(c, para2, 16 * mm, y, width -
                           32 * mm, 4.4 * mm, "Helvetica", 9)

    y -= 1.5 * mm
    para3 = (
        "Endapo utashindwa kukamilisha malipo ndani ya siku saba (7), Halmashauri itachukua hatua stahiki za kisheria "
        "ikiwa ni pamoja na kuondoa mabango husika kwa gharama zako na kufungua shauri mahakamani."
    )
    y = _draw_wrapped_text(c, para3, 16 * mm, y, width -
                           32 * mm, 4.4 * mm, "Helvetica", 9)

    # 6. Signatory & Recipient Acknowledgement Block
    y -= 4 * mm
    c.setFont("Helvetica-Bold", 9.5)
    c.drawCentredString(width / 2, y, os.getenv("SIGNATORY_NAME",
                        "KAIMU MKURUGENZI WA JIJI LA ARUSHA"))

    y -= 7 * mm
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(16 * mm, y, "Uthibitisho wa Kupokelewa kwa Ilani:")
    y -= 4.5 * mm
    c.setFont("Helvetica", 8.5)
    c.drawString(16 * mm, y, "Jina la Mpokeaji: .........................................   Wadhifa: ...........................   Simu: ...........................   Sahihi: .................")

    # 7. Itemized Consolidated Table (LOCATION | TYP | QTY | SIDE | L(FT) | W(FT) | RATE | AMOUNT)
    y -= 8 * mm
    c.setFillColor(colors.HexColor("#1B365D"))
    c.rect(16 * mm, y - 1.5 * mm, width - 32 *
           mm, 6.5 * mm, fill=True, stroke=False)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(
        18 * mm, y, f"MCHANGANUO WA MABANGO / MAGARI - {notice_data['company_name'].upper()}")

    y -= 6.5 * mm
    c.setFillColor(colors.HexColor("#E2E8F0"))
    c.rect(16 * mm, y - 1.5 * mm, width - 32 *
           mm, 6 * mm, fill=True, stroke=True)
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 8)

    cols = [18 * mm, 74 * mm, 88 * mm, 100 * mm,
            114 * mm, 130 * mm, 148 * mm, width - 18 * mm]
    c.drawString(cols[0], y, "LOCATION / PLATE NO.")
    c.drawString(cols[1], y, "TYP")
    c.drawString(cols[2], y, "QTY")
    c.drawString(cols[3], y, "SIDE")
    c.drawString(cols[4], y, "L(FT)")
    c.drawString(cols[5], y, "W(FT)")
    c.drawString(cols[6], y, "RATE")
    c.drawRightString(cols[7], y, "AMOUNT (TZS)")

    c.setFont("Helvetica", 8)
    for item in notice_data["items"]:
        y -= 6 * mm
        c.rect(16 * mm, y - 1.5 * mm, width - 32 *
               mm, 6 * mm, fill=False, stroke=True)
        loc_label = item["location_name"]
        if item.get("asset_category") == "VEHICLE_BRANDING" and item.get("plate_number"):
            loc_label = f"{loc_label} [GARI: {item['plate_number']}]"
        c.drawString(cols[0], y, loc_label[:34])
        c.drawString(cols[1], y, item["sign_type"])
        c.drawString(cols[2], y, str(item["quantity"]))
        c.drawString(cols[3], y, str(item["sides"]))
        c.drawString(cols[4], y, f"{float(item['length_ft']):.2f}")
        c.drawString(cols[5], y, f"{float(item['width_ft']):.2f}")
        c.drawString(cols[6], y, f"{float(item['rate_per_sqft_tzs']):,.0f}")
        c.drawRightString(cols[7], y, f"{float(item['amount_tzs']):,.2f}")

    # Summary Totals (Current Bill + Outstanding Arrears = Total Payables)
    current_bill = float(notice_data["current_bill_tzs"])
    outstanding = float(notice_data.get("outstanding_tzs", 0.0))

    summary_rows = [
        (f"CURRENT BILL FOR {fy}", current_bill, False),
        (f"OUTSTANDING ARREARS ({notice_data.get('arrears_period', '2025-2026')})",
         outstanding, False),
        ("TOTAL PAYABLES (TSHS)", total_payable, True),
    ]
    for label, val, is_bold in summary_rows:
        y -= 6 * mm
        c.setFillColor(colors.HexColor("#FEF3C7") if is_bold else colors.white)
        c.rect(16 * mm, y - 1.5 * mm, width - 32 *
               mm, 6 * mm, fill=True, stroke=True)
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold" if is_bold else "Helvetica", 8.5)
        c.drawRightString(cols[6] + 15 * mm, y, label)
        c.drawRightString(cols[7], y, f"{val:,.2f}")

    # 8. TAUSI Portal Payment Instructions + Verification QR Code
    y -= 10 * mm
    box_height = 28 * mm
    c.setFillColor(colors.HexColor("#EFF6FF"))
    c.rect(16 * mm, y - box_height + 5 * mm, width -
           32 * mm, box_height, fill=True, stroke=True)

    c.setFillColor(colors.HexColor("#1E3A8A"))
    c.setFont("Helvetica-Bold", 9)
    c.drawString(
        19 * mm, y, "MAELEKEZO YA MALIPO KUPITIA MFUMO WA TAUSI (tausi.tamisemi.go.tz):")

    c.setFillColor(colors.black)
    c.setFont("Helvetica", 8)
    c.drawString(19 * mm, y - 5 * mm,
                 "1. Ingia kwenye mfumo wa TAUSI (tausi.tamisemi.go.tz) au ofisi za Halmashauri ukiwa na namba hii ya kumbukumbu.")
    c.drawString(19 * mm, y - 9.5 * mm,
                 f"2. Chagua huduma ya 'Ada ya Mabango / Advertising Fee' na ingiza kiasi cha TSH {total_payable:,.0f}/= kupata Control Number.")
    c.drawString(19 * mm, y - 14 * mm,
                 "3. Lipa kupitia M-Pesa, Tigo Pesa, Airtel Money, HaloPesa, NMB, au CRDB kwa kutumia Control Number uliyopata.")
    c.drawString(19 * mm, y - 18.5 * mm,
                 f"Kumbukumbu ya Uhakiki (Ref): {notice_data['reference_number']}  |  Imetolewa na: ASCERICS Revenue System")

    qr_img = qrcode.make(
        f"REF:{notice_data['reference_number']}|BIZ:{notice_data['company_name']}|AMT:{total_payable}|TAUSI:tausi.tamisemi.go.tz")
    temp_qr = f"{output_pdf_path}_qr.png"
    qr_img.save(temp_qr)
    c.drawImage(temp_qr, width - 42 * mm, y - 21 *
                mm, width=23 * mm, height=23 * mm)
    if os.path.exists(temp_qr):
        os.remove(temp_qr)

    # 9. Page 2: Photographic Evidence Appendix (All Captured Mabango & Vehicle Plates)
    c.showPage()
    c.setFillColor(colors.HexColor("#102442"))
    c.rect(0, height - 22 * mm, width, 22 * mm, fill=True, stroke=False)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(width / 2, height - 14 * mm,
                        f"KIAMBATISHO CHA PICHA ZA USHAHIDI - {notice_data['reference_number']}")

    img_y = height - 32 * mm
    for idx, item in enumerate(notice_data["items"], start=1):
        if img_y < 75 * mm:
            c.showPage()
            img_y = height - 25 * mm

        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 9.5)
        plate_info = f" | Plate No: {item['plate_number']}" if item.get(
            "plate_number") else ""
        c.drawString(
            16 * mm, img_y, f"{idx}. {item['location_name']}{plate_info} — {item['length_ft']}ft x {item['width_ft']}ft ({item['sign_type']}) = {float(item['amount_tzs']):,.0f} TZS")

        if os.path.exists(item["annotated_image_path"]):
            c.drawImage(item["annotated_image_path"], 16 * mm, img_y - 58 *
                        mm, width=110 * mm, height=55 * mm, preserveAspectRatio=True)

        c.setFont("Helvetica", 7.5)
        c.drawString(130 * mm, img_y - 12 * mm,
                     f"Qty: {item['quantity']} | Sides: {item['sides']}")
        c.drawString(130 * mm, img_y - 18 * mm,
                     f"Rate: {float(item['rate_per_sqft_tzs']):,.0f} TZS/sq.ft")
        c.drawString(130 * mm, img_y - 24 * mm,
                     f"Method: {item.get('measurement_method', 'CAMERA_FOV')}")
        c.drawString(130 * mm, img_y - 30 * mm, "SHA-256 Lock:")
        c.drawString(130 * mm, img_y - 35 * mm,
                     f"{item['measurement_hash'][:28]}...")

        img_y -= 66 * mm

    c.save()
    return output_pdf_path
