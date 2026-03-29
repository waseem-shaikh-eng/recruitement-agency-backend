
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
import pdfkit
import chardet
from .DataExtraction import *
import email


def extractDocument(extension, file=None, body="", user=None):
    docExtensionList = ['.docs', '.docx']
    if extension.lower() in docExtensionList:
        return readDocumentFile(filename=file, body=body, user=user)
    elif extension.lower() == ".pdf":
        return readPdf(filename=file, user=user)
    elif extension.lower() in '.eml':
        msg = email.message_from_file(open(file))
        attachments = msg.get_payload()
        for attachment in attachments:
            filename = attachment.get_filename()
            if filename:
                name, extension = os.path.splitext(attachment.get_filename())
                with open(f"{settings.MEDIA_ROOT}/{filename}", 'wb+') as fp:
                    fp.write(attachment.get_payload(decode=True))
                return extension.extractDocument(extension, f"{settings.MEDIA_ROOT}/{filename}",
                                                 emailBody=attachments)
            else:
                continue
    else:
        return {"html": "html file"}


def resume_rating(object):
    total = 9
    obtain = 9
    reason = ""
    if not object.get("email"):
        obtain = 1
        reason = "Email and phone number are missing"
        percent = (obtain / total) * 100
        return {"score": obtain, "reason": reason}
    if not object.get('mobile'):
        obtain -= 1
        reason += "Phone number is missing."
    if not object.get('first_name') and not object.get('last_name'):
        obtain -= 1
        reason += "Name is missing"
    if not object.get('address'):
        obtain -= 1
        reason += "Address is missing."
    if not object.get('skill'):
        obtain -= 1
        reason += "Skills are missing."
    if not object.get('experience'):
        obtain -= 1
        reason += "Experience details are missing."
    if not object.get('work_status'):
        obtain -= 1
        reason += "Work status is missing."
    if not object.get('relocate'):
        obtain -= 1
        reason += "Relocation preference is missing."
    percent = (obtain / total) * 100
    return {"score": percent, "reason": reason}


def convertDocxToPdf(pdf_temp, file):
    doc = Document(os.path.join(settings.MEDIA_ROOT, file.name))
    pdf = SimpleDocTemplate(pdf_temp.name, pagesize=letter)
    styles = getSampleStyleSheet()
    content = []

    for paragraph in doc.paragraphs:
        runs = paragraph.runs
        text = ""
        for run in runs:
            run_text = run.text
            if run.bold:
                run_text = "<b>" + run_text + "</b>"
            if run.italic:
                run_text = "<i>" + run_text + "</i>"
            if run.underline:
                run_text = "<u>" + run_text + "</u>"
            text += run_text
        if text.strip():  # Only add non-empty paragraphs
            content.append(Paragraph(text, styles['Normal']))
    pdf.build(content)

def convertDocxToHTML(pdf_temp, file):
    try:
        pdfkit.from_file(file, pdf_temp)
        print("Conversion completed successfully!")
    except Exception as e:
        print("Error:", e)


def decodeString(fstr : str, version = "utf-16"):
    result = chardet.detect(fstr)
    return fstr.decode(result['encoding'])


def remove_non_linkedin_urls(text):
    all_urls_pattern = r'http[s]?://\S+'
    linkedin_pattern = r'http[s]?://(?:www\.)?linkedin\.com/\S+'

    linkedin_urls = re.findall(linkedin_pattern, text)

    cleaned_text = re.sub(all_urls_pattern, '', text)

    for url in linkedin_urls:
        cleaned_text += f' {url}'

    return cleaned_text.strip()


def get_current_selling_value():
    obj = TotalCalculation.objects.all().first()
    current_resume = obj.current_unique_resume
    query = CoinsPerMillion.objects.all().order_by("resume_permillion")
    current_resume //= 1000000
    ap = query.filter(resume_permillion__lte=current_resume).last()
    if ap:
        return ap.cent * 10
    else:
        return query.first().cent * 10

def get_network_value():
    obj = TotalCalculation.objects.all().first()
    current_resume = obj.current_unique_resume
    try:
        tv = TransactionValue.objects.get(min_value__lte=current_resume, max_value__gte=current_resume)
        cent = tv.cent
        return cent
    except TransactionValue.DoesNotExist:
        return 1

def get_resume_value():
    obj = TotalCalculation.objects.all().first()
    return obj.amount
