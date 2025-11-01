from flask import request, jsonify
import logging
import os
import base64
from agentmail import AgentMail
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_RIGHT
from datetime import datetime, timedelta
import uuid

# Get logger
logger = logging.getLogger(__name__)

# AgentMail setup
AGENTMAIL_API_KEY = os.environ.get("AGENTMAIL_API_KEY")
#AGENTMAIL_INBOX_ID = "bluestairs_ai@agentmail.to"  # Replace with your inbox ID from AgentMail
AGENTMAIL_INBOX_ID = "bluestairs_a_i@agentmail.to"  # Replace with your inbox ID from AgentMail
agentmail_client = AgentMail(api_key=AGENTMAIL_API_KEY) if AGENTMAIL_API_KEY else None


def send_psa_email(email_address, purchase_amount, property_address="", seller_name="", buyer_name="", 
                   earnest_money=1000, closing_days=30, inspection_days=10):
    """
    Generate comprehensive PSA PDF and send it via email using AgentMail
    
    Args:
        email_address (str): Recipient email address
        purchase_amount (str/float): Purchase amount for the property
        property_address (str): Full property address
        seller_name (str): Name of the seller
        buyer_name (str): Name of the buyer (or "and/or assigns" for wholesaling)
        earnest_money (int): Earnest money deposit amount
        closing_days (int): Number of days until closing
        inspection_days (int): Number of days for inspection period
        
    Returns:
        dict: Response with success status and email ID
    """
    if not agentmail_client:
        raise ValueError("AgentMail API key not configured")
    
    # Generate PDF file
    pdf_filename = f"psa_{uuid.uuid4().hex[:8]}.pdf"
    pdf_path = f"/tmp/{pdf_filename}"
    
    # Calculate dates
    agreement_date = datetime.now()
    closing_date = agreement_date + timedelta(days=closing_days)
    inspection_deadline = agreement_date + timedelta(days=inspection_days)
    
    # Create PDF document with margins
    doc = SimpleDocTemplate(
        pdf_path, 
        pagesize=letter,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=72
    )
    styles = getSampleStyleSheet()
    story = []
    
    # Define custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#000000'),
        alignment=TA_CENTER,
        spaceAfter=12,
        fontName='Helvetica-Bold'
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=12,
        textColor=colors.HexColor('#000000'),
        spaceAfter=6,
        spaceBefore=12,
        fontName='Helvetica-Bold'
    )
    
    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#000000'),
        alignment=TA_JUSTIFY,
        spaceAfter=6,
        leading=14
    )
    
    numbered_style = ParagraphStyle(
        'NumberedSection',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#000000'),
        alignment=TA_JUSTIFY,
        spaceAfter=8,
        spaceBefore=4,
        leading=14,
        leftIndent=20
    )
    
    # Title
    story.append(Paragraph("PURCHASE AND SALE AGREEMENT", title_style))
    story.append(Spacer(1, 0.2*inch))
    
    # Agreement date and parties
    story.append(Paragraph(
        f"This Purchase and Sale Agreement (\"Agreement\") is entered into this {agreement_date.strftime('%d')} day of "
        f"{agreement_date.strftime('%B, %Y')}, by and between:",
        body_style
    ))
    story.append(Spacer(1, 0.15*inch))
    
    # Parties table
    parties_data = [
        ["SELLER:", seller_name if seller_name else "________________________________"],
        ["", "(\"Seller\")"],
        ["", ""],
        ["BUYER:", f"{buyer_name if buyer_name else '________________________________'} and/or assigns"],
        ["", "(\"Buyer\")"]
    ]
    parties_table = Table(parties_data, colWidths=[1.2*inch, 4.5*inch])
    parties_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(parties_table)
    story.append(Spacer(1, 0.2*inch))
    
    # Recitals
    story.append(Paragraph("WITNESSETH:", heading_style))
    story.append(Paragraph(
        "WHEREAS, Seller is the owner of certain real property and desires to sell said property; and",
        body_style
    ))
    story.append(Paragraph(
        "WHEREAS, Buyer desires to purchase said property upon the terms and conditions hereinafter set forth;",
        body_style
    ))
    story.append(Paragraph(
        "NOW, THEREFORE, in consideration of the mutual covenants and agreements herein contained, and for other good and valuable consideration, the receipt and sufficiency of which are hereby acknowledged, the parties agree as follows:",
        body_style
    ))
    story.append(Spacer(1, 0.15*inch))
    
    # Section 1: Property
    story.append(Paragraph("1. PROPERTY", heading_style))
    story.append(Paragraph(
        f"Seller agrees to sell and convey to Buyer, and Buyer agrees to purchase from Seller, the real property located at:",
        numbered_style
    ))
    story.append(Paragraph(
        f"<b>{property_address if property_address else '________________________________________________________________'}</b>",
        numbered_style
    ))
    story.append(Paragraph(
        "together with all improvements, fixtures, and appurtenances thereto (collectively, the \"Property\").",
        numbered_style
    ))
    
    # Section 2: Purchase Price
    story.append(Paragraph("2. PURCHASE PRICE", heading_style))
    story.append(Paragraph(
        f"The total purchase price for the Property shall be <b>${purchase_amount:,}</b> (U.S. Dollars) "
        f"(the \"Purchase Price\"), payable as follows:",
        numbered_style
    ))
    story.append(Paragraph(
        f"a) Earnest Money Deposit: <b>${earnest_money:,}</b> to be deposited within three (3) business days of execution of this Agreement into escrow with a mutually agreed upon title company or escrow agent.",
        numbered_style
    ))
    story.append(Paragraph(
        f"b) Balance of Purchase Price: <b>${purchase_amount - earnest_money:,}</b> to be paid at closing in cash, certified funds, or wire transfer.",
        numbered_style
    ))
    
    # Section 3: Closing Date
    story.append(Paragraph("3. CLOSING DATE", heading_style))
    story.append(Paragraph(
        f"The closing of this transaction (\"Closing\") shall occur on or before {closing_date.strftime('%B %d, %Y')}, "
        f"or such other date as mutually agreed upon by the parties in writing. Time is of the essence regarding the Closing date.",
        numbered_style
    ))
    
    # Section 4: Inspection Period
    story.append(Paragraph("4. INSPECTION PERIOD", heading_style))
    story.append(Paragraph(
        f"Buyer shall have until {inspection_deadline.strftime('%B %d, %Y')} (\"Inspection Period\") to conduct any and all inspections, "
        f"investigations, tests, surveys, and other studies of the Property at Buyer's sole expense. Buyer may terminate this Agreement "
        f"for any reason or no reason during the Inspection Period by providing written notice to Seller. Upon such termination, "
        f"the earnest money deposit shall be returned to Buyer in full.",
        numbered_style
    ))
    
    # Section 5: Title
    story.append(Paragraph("5. TITLE", heading_style))
    story.append(Paragraph(
        "Seller shall convey marketable and insurable title to the Property by warranty deed, free and clear of all liens, "
        "encumbrances, easements, and restrictions except those of record that do not materially affect the value or use of the Property. "
        "Seller shall provide a title commitment for owner's title insurance at Seller's expense within seven (7) days of acceptance. "
        "Buyer shall have five (5) business days after receipt of the title commitment to review and approve the condition of title. "
        "If title is not acceptable to Buyer, Buyer may terminate this Agreement and receive a full refund of the earnest money deposit.",
        numbered_style
    ))
    
    # Section 6: Condition of Property
    story.append(Paragraph("6. CONDITION OF PROPERTY - AS IS SALE", heading_style))
    story.append(Paragraph(
        "Buyer acknowledges and agrees that Buyer is purchasing the Property in its present \"AS-IS, WHERE-IS\" condition with all faults. "
        "Buyer has had the opportunity to conduct inspections and investigations of the Property. Seller makes no representations or "
        "warranties regarding the condition of the Property, including but not limited to the condition of the roof, foundation, "
        "plumbing, electrical, HVAC systems, appliances, or any other aspects of the Property. Buyer assumes all responsibility for "
        "the condition and repair of the Property. BUYER EXPRESSLY WAIVES ANY CLAIMS AGAINST SELLER FOR THE CONDITION OF THE PROPERTY.",
        numbered_style
    ))
    
    # Section 7: Assignment
    story.append(Paragraph("7. ASSIGNMENT", heading_style))
    story.append(Paragraph(
        "Buyer shall have the right to assign this Agreement and all rights hereunder to any person or entity without the consent of Seller. "
        "Upon assignment, the assignee shall assume all of Buyer's obligations under this Agreement, but Buyer shall not be released from "
        "liability hereunder unless Seller provides written consent. Seller agrees to cooperate with Buyer in the assignment of this Agreement.",
        numbered_style
    ))
    
    # Section 8: Financing
    story.append(Paragraph("8. FINANCING", heading_style))
    story.append(Paragraph(
        "This Agreement is NOT contingent upon Buyer obtaining financing. Buyer represents that Buyer has sufficient funds or financing "
        "arrangements in place to complete this purchase on or before the Closing date.",
        numbered_style
    ))
    
    # Section 9: Closing Costs
    story.append(Paragraph("9. CLOSING COSTS", heading_style))
    story.append(Paragraph(
        "Buyer and Seller shall each pay their own closing costs. Seller shall pay for the owner's title insurance policy, "
        "transfer taxes, recording fees for deed, and any costs to cure title defects. Buyer shall pay for any lender's title "
        "insurance policy, recording fees for buyer's documents, and any other costs associated with Buyer's financing (if applicable). "
        "Each party shall pay their own attorney's fees.",
        numbered_style
    ))
    
    # Section 10: Possession
    story.append(Paragraph("10. POSSESSION", heading_style))
    story.append(Paragraph(
        "Possession of the Property shall be delivered to Buyer at Closing. The Property shall be delivered vacant and free of all "
        "personal property and debris unless otherwise agreed in writing. If the Property is occupied, Seller shall be responsible for "
        "delivering the Property vacant.",
        numbered_style
    ))
    
    # Section 11: Prorations
    story.append(Paragraph("11. PRORATIONS", heading_style))
    story.append(Paragraph(
        "Real property taxes, homeowner's association dues (if applicable), rents (if applicable), and utilities shall be prorated "
        "as of the Closing date. Seller shall be responsible for all such items through the day prior to Closing, and Buyer shall be "
        "responsible for such items from and after the Closing date.",
        numbered_style
    ))
    
    # Section 12: Default
    story.append(Paragraph("12. DEFAULT", heading_style))
    story.append(Paragraph(
        "If Buyer defaults under this Agreement after expiration of the Inspection Period, Seller's sole remedy shall be to retain "
        "the earnest money deposit as liquidated damages. If Seller defaults under this Agreement, Buyer may elect to either: "
        "(a) terminate this Agreement and receive a refund of the earnest money deposit, or (b) seek specific performance of this Agreement.",
        numbered_style
    ))
    
    story.append(PageBreak())
    
    # Section 13: Disclosures
    story.append(Paragraph("13. SELLER DISCLOSURES", heading_style))
    story.append(Paragraph(
        "Seller shall provide any required property disclosure statements as mandated by state law within five (5) days of acceptance. "
        "Seller represents and warrants that Seller has no knowledge of any material defects in the Property that have not been disclosed "
        "to Buyer, except as provided in the AS-IS provision above.",
        numbered_style
    ))
    
    # Section 14: Representations
    story.append(Paragraph("14. BUYER'S REPRESENTATIONS", heading_style))
    story.append(Paragraph(
        "Buyer represents and warrants that: (a) Buyer has the financial capacity to complete this purchase; "
        "(b) Buyer has conducted or will conduct sufficient due diligence on the Property during the Inspection Period; "
        "(c) Buyer is not relying on any representations or warranties by Seller except as expressly set forth in this Agreement.",
        numbered_style
    ))
    
    # Section 15: Time is of the Essence
    story.append(Paragraph("15. TIME IS OF THE ESSENCE", heading_style))
    story.append(Paragraph(
        "Time is of the essence with respect to all dates and deadlines set forth in this Agreement. Failure to meet any deadline "
        "may constitute a default unless extended by written agreement of both parties.",
        numbered_style
    ))
    
    # Section 16: Entire Agreement
    story.append(Paragraph("16. ENTIRE AGREEMENT", heading_style))
    story.append(Paragraph(
        "This Agreement constitutes the entire agreement between the parties and supersedes all prior negotiations, representations, "
        "and agreements. This Agreement may not be modified except by written instrument signed by both parties.",
        numbered_style
    ))
    
    # Section 17: Governing Law
    story.append(Paragraph("17. GOVERNING LAW", heading_style))
    story.append(Paragraph(
        "This Agreement shall be governed by and construed in accordance with the laws of the state in which the Property is located.",
        numbered_style
    ))
    
    # Section 18: Notices
    story.append(Paragraph("18. NOTICES", heading_style))
    story.append(Paragraph(
        "All notices required or permitted under this Agreement shall be in writing and shall be deemed delivered when: "
        "(a) delivered personally; (b) sent by email with confirmation of receipt; (c) sent by certified mail, return receipt requested; "
        "or (d) sent by overnight courier service.",
        numbered_style
    ))
    
    # Section 19: Additional Terms
    story.append(Paragraph("19. ADDITIONAL TERMS AND CONDITIONS", heading_style))
    story.append(Paragraph(
        "a) This Agreement is subject to Buyer's approval of the Property's condition, title, and all other aspects of the transaction.",
        numbered_style
    ))
    story.append(Paragraph(
        "b) Seller agrees to maintain the Property and keep all utilities on until Closing.",
        numbered_style
    ))
    story.append(Paragraph(
        "c) If any provision of this Agreement is held to be invalid or unenforceable, the remaining provisions shall remain in full force and effect.",
        numbered_style
    ))
    story.append(Paragraph(
        "d) This Agreement may be executed in counterparts, each of which shall be deemed an original and all of which together shall constitute one and the same instrument.",
        numbered_style
    ))
    
    story.append(Spacer(1, 0.3*inch))
    
    # Signature Section
    story.append(Paragraph("IN WITNESS WHEREOF, the parties have executed this Agreement as of the date first written above.", body_style))
    story.append(Spacer(1, 0.3*inch))
    
    # Signature blocks
    sig_data = [
        ["SELLER:", "", "BUYER:", ""],
        ["", "", "", ""],
        ["_________________________________", "", "_________________________________", ""],
        ["Signature", "", "Signature", ""],
        ["", "", "", ""],
        ["_________________________________", "", "_________________________________", ""],
        ["Printed Name", "", "Printed Name", ""],
        ["", "", "", ""],
        ["_________________________________", "", "_________________________________", ""],
        ["Date", "", "Date", ""],
        ["", "", "", ""],
        ["_________________________________", "", "_________________________________", ""],
        ["Address", "", "Address", ""],
        ["", "", "", ""],
        ["_________________________________", "", "_________________________________", ""],
        ["City, State, ZIP", "", "City, State, ZIP", ""],
        ["", "", "", ""],
        ["_________________________________", "", "_________________________________", ""],
        ["Email", "", "Email", ""],
        ["", "", "", ""],
        ["_________________________________", "", "_________________________________", ""],
        ["Phone", "", "Phone", ""],
    ]
    
    sig_table = Table(sig_data, colWidths=[2.7*inch, 0.3*inch, 2.7*inch, 0.3*inch])
    sig_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
        ('FONTNAME', (2, 0), (2, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
    ]))
    story.append(sig_table)
    
    # Build PDF
    doc.build(story)
    
    logger.info(f"Generated PSA PDF: {pdf_path}")
    
    # Read and encode PDF file for AgentMail
    with open(pdf_path, 'rb') as pdf_file:
        pdf_content = pdf_file.read()
        encoded_pdf = base64.b64encode(pdf_content).decode()
    
    # Send email with PDF attachment using AgentMail
    sent_message = agentmail_client.inboxes.messages.send(
        inbox_id=AGENTMAIL_INBOX_ID,
        to=email_address,
        subject='Your Purchase and Sale Agreement',
        text='Please find attached the Purchase and Sale Agreement for your property. Please review and sign at your earliest convenience.',
        attachments=[{
            "content": encoded_pdf,
            "filename": pdf_filename,
            "content_type": "application/pdf"
        }]
    )
    
    logger.info(f"PSA email sent to {email_address} with message ID: {sent_message.message_id}")
    
    # Clean up PDF file
    try:
        os.remove(pdf_path)
    except Exception as e:
        logger.warning(f"Could not remove temporary PDF file: {e}")
    
    return {
        'success': True,
        'message_id': sent_message.message_id,
        'message': 'PSA sent successfully'
    }


def init_routes(app, supabase):
    @app.route('/send_psa', methods=['POST'])
    def send_psa():
        """
        Endpoint to send PSA to property seller
        Expects JSON with:
        - email_address (required): Recipient email
        - purchase_amount (required): Purchase price for the property
        - property_address (optional): Full property address
        - seller_name (optional): Seller's full name
        - buyer_name (optional): Buyer's full name
        - earnest_money (optional): Earnest money deposit amount (default: 1000)
        - closing_days (optional): Days until closing (default: 30)
        - inspection_days (optional): Days for inspection period (default: 10)
        """
        try:
            data = request.json
            logger.info(f"RAW REQUEST DATA: {data}")
            
            # Required fields
            email_address = data.get('email_address')
            purchase_amount = data.get('purchase_amount')
            
            # Optional fields with defaults
            property_address = data.get('property_address', '')
            seller_name = data.get('seller_name', '')
            buyer_name = data.get('buyer_name', '')
            earnest_money = data.get('earnest_money', 1000)
            closing_days = data.get('closing_days', 30)
            inspection_days = data.get('inspection_days', 10)

            logger.info(f"RECEIVED PSA REQUEST to {email_address} for ${purchase_amount}")
            
            # Validate required input
            if not email_address:
                return jsonify({'error': 'email_address is required'}), 400
            
            if not purchase_amount:
                return jsonify({'error': 'purchase_amount is required'}), 400
            
            # Convert purchase_amount to float if it's a string
            try:
                purchase_amount = float(purchase_amount)
            except ValueError:
                return jsonify({'error': 'purchase_amount must be a valid number'}), 400
            
            # Validate earnest_money
            try:
                earnest_money = int(earnest_money)
            except ValueError:
                return jsonify({'error': 'earnest_money must be a valid number'}), 400
            
            logger.info(f"Sending PSA to {email_address} for ${purchase_amount}")
            
            # Call the separate function
            result = send_psa_email(
                email_address=email_address,
                purchase_amount=purchase_amount,
                property_address=property_address,
                seller_name=seller_name,
                buyer_name=buyer_name,
                earnest_money=earnest_money,
                closing_days=closing_days,
                inspection_days=inspection_days
            )
            
            return jsonify(result), 200
            
        except Exception as e:
            logger.error(f"Error sending PSA: {str(e)}")
            return jsonify({'error': str(e)}), 500
    
    return app
