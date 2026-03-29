import pdfplumber
from django.core.cache import cache
from docx import Document
from docx.oxml.ns import qn
import regex as re
import html2text
from .models import *
from django.conf import settings
from bs4 import BeautifulSoup
from masterdata.models import *
import difflib
from django.db.models import Q
from mammoth import convert_to_html, convert_to_markdown
from docx.opc.constants import RELATIONSHIP_TYPE as RT

from .transformers import find_difference, semantic_diff_v2

is_found_from_phone = False


def extractData(file_data, htmlFile=None, fullName=None, address=None, user=None):
    var = ''
    blockKeyword = list(BlockKeyword.objects.all().values_list('keyword', flat=True).distinct())
    for f in file_data.strip().splitlines():
        if not any(keyword in f for keyword in blockKeyword):
            var += f + "\n"

    var = var.replace("\n\n", "\n")
    var = re.sub(' +', ' ', var)

    linkedIn = extrackLinkIn(var)
    email = extractEmail(var)
    phone = findPhone(var)
    version = setVersion(var, email, user)
    cityByAreaCode = extractCityByAreaCode(var, phone)
    experience = extractExperience(var)
    location = extractLastJobState(experience)
    if location:
        last_job_city = location[0]
        last_job_state = location[1]
        last_job_zipcode = location[2]
    with_mobile_state = cityByAreaCode[3]
    with_mobile_zipcode = cityByAreaCode[2]
    with_mobile_city = cityByAreaCode[0]
    state = cityByAreaCode[3] if is_found_from_phone else extractState(var)
    city = cityByAreaCode[0] if is_found_from_phone else extractCity(var, state)
    zipCode = cityByAreaCode[2] if is_found_from_phone else extractZipCode(var, city, state)
    workStatus = extractWorkStatus(var)
    relocate = Relocate(var)
    securityClearance = SecurityClearance(var)
    technicalSkill = extractTechnicalSkill(var)
    currentCareer = extractCurrentCareer(var)
    selectedLocation = extractSelectedLocation(var)
    targetJob = extractTargetJob(var)
    willingnessToTravel = extractWillingnessToTravel(var)
    occupation = extractOccupation(var)
    workLocation = extractWorkLocation(experience)

    if not fullName:
        fullName = extractName(file_data)
    if not address:
        address = extractAddress(var, city)

    return {'first_name': fullName[0],
            'last_name': " ".join(fullName[1:]) if len(fullName) >= 2 else "",
            "email": email,
            "mobile": phone,
            "address": address,
            "city": city,
            "Zipcode": zipCode,
            "state": state,
            "last_job_state": last_job_state,
            "last_job_city": last_job_city,
            "last_job_zipcode": last_job_zipcode,
            "with_mobile_zipcode": with_mobile_zipcode,
            "with_mobile_city": with_mobile_city,
            "with_mobile_state": with_mobile_state,
            'workStatus': workStatus,
            'relocate': relocate,
            "experience": experience,
            'linkedIn': linkedIn,
            'securityClearance': securityClearance,
            'skillset': technicalSkill,
            'currentCareer': currentCareer,
            'selectedLocation': selectedLocation,
            'targetJob': targetJob,
            'willingnessToTravel': willingnessToTravel,
            'occupation': occupation,
            'template_data': htmlFile,
            'actual_data': var,
            'work_location': workLocation,
            'version': version
            }


def readPdf(filename, user=None):
    var = ""
    html = ""
    file_data = ''
    with pdfplumber.open(filename) as pdf:
        first_page = pdf.pages
        for p in first_page:
            var += file_data + p.extract_text() + "\n"
    html = var.replace("\t\r", '&nbsp;&nbsp;') + '<br>'
    html = re.sub('\s\s\s+', '<br>', html)
    html = re.sub('\s\s+', '<br>', html)
    html = re.sub('-­‐', '-', html)
    var = var.replace("\t\r", '') + '\n'
    var = re.sub('\s\s\s+', '\n', var)
    var = re.sub('\s\s+', ' ', var)
    var = re.sub('-­‐', '-', var)
    return extractData(var, htmlFile=html, user=user)



def iter_hyperlink_rels(rels):
    for rel in rels:
        if rels[rel].reltype == RT.HYPERLINK:
            yield rels[rel]._target


def readDocumentFile(filename, body, user):
    var = ""
    doc = Document(filename)
    hyperlinks = []
    sections = doc.sections
    for sec in sections:
        for table in sec.header.tables:
            for i, row in enumerate(table.rows):
                # text = (cell.text for cell in row.cells)
                for cell in row.cells:
                    var = var + cell.text + '\n'
        for p in sec.header.paragraphs:
            if p.text != "":
                var = var + p.text.replace("\t", '') + '\n'
        for p in sec.first_page_header.paragraphs:
            if p.text != "":
                var = var + p.text.replace("\t", '') + '\n'
        for table in sec.first_page_header.tables:
            for i, row in enumerate(table.rows):
                for cell in row.cells:
                    var = var + cell.text + '\n'
    rels = doc.part.rels

    print(iter_hyperlink_rels(rels))

    for paragraph in doc.paragraphs:
        runs = []
        for run in paragraph.runs:
            runs.append(run.text)
        var += "\n" + "".join(runs)

    return extractData(var, htmlFile=convertDocumentFileToHTML(filename), user=user)


def convertDocumentFileToHTML(filename):
    var = ""
    doc = Document(filename)
    body = convert_to_html(filename)
    sections = doc.sections
    for sec in sections:
        for table in sec.header.tables:
            for i, row in enumerate(table.rows):
                # text = (cell.text for cell in row.cells)
                for cell in row.cells:
                    var = var + cell.text + '\n'
        for p in sec.header.paragraphs:
            if p.text != "":
                var = var + "<p><strong>" + p.text.replace("\t", '') + "</strong></p>" + '\n'
        for p in sec.first_page_header.paragraphs:
            if p.text != "":
                var = var + "<p><strong>" + p.text.replace("\t", '') + "</strong></p>" + '\n'
        for table in sec.first_page_header.tables:
            for i, row in enumerate(table.rows):
                # text = (cell.text for cell in row.cells)
                for cell in row.cells:
                    var = var + cell.text + '\n'
    var = var + "\n" + body.value
    return var


def readHTML(filename):
    var = ''
    fullName = None
    file = open(f"{filename}", encoding='utf-8')
    var = file.read()
    file.close()
    file = open(f"{filename}", encoding='utf-8')
    bs = BeautifulSoup(file, features="lxml")
    firstName = bs.find('firstname')
    lastName = bs.find('lastname')
    if firstName and lastName:
        fullName = f"{firstName.get_text()} {lastName.get_text()}"
    address = bs.find('div', {"class": "xsllinespacing"}).get_text()
    file.close()
    textHandler = html2text.HTML2Text()
    var = textHandler.handle(var)
    var = var.replace('*', "")
    var = var.replace('|', "")
    var = var.replace('-', "")
    return extractData(var, fullName, address)


def readOther(filename):
    var = ''
    file = open(f"{settings.MEDIA_ROOT}/{filename}", encoding='latin')
    file_data = file.read()
    for f in file_data:
        var += f
    file.close()
    var = var.replace('*', "")
    var = var.replace('|', "")
    var = var.replace('-', "")
    return extractData(var)


def extractName(var):
    var = "" + "\n".join(var.split("\n")[0:7])
    fullname = "unable to extract"
    nameregexByName = re.search(r'(?<=Name:).*', var)
    if nameregexByName:
        fullname = nameregexByName.group(0)
        fullname = fullname.strip()
        return fullname.split(" ")
    nameregex = re.search(r'[\w].*', var)
    if nameregex:
        fullname = nameregex.group(0)
        fullname = " ".join(fullname.split(" ")[0:2])
    fullname = re.sub('[^A-Za-z0-9\s]+', '', fullname.strip())
    return fullname.title().split(" ")


def extractEmail(var):
    emails = []
    emailReg = re.compile(r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*@(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?")
    emails = list(re.findall(emailReg, var))
    for email in emails:
        emailname, domain = email.split("@")
        dbPresent = BlockDomain.objects.filter(domain=domain)
        if dbPresent:
            emails.remove(email)
    return getUnique(emails)


def findPhone(var):
    phone = []
    regex = '(?:\+?1[-. ]?)?\(?([0-9]{3})\)?[-. ]?([0-9]{3})[-. ]{1,}?([0-9]{4})'
    phones = list(re.findall(regex, var))
    if phones:
        for j in phones:
            phone.append(re.sub('[^A-Za-z0-9]+', '', ''.join(j)))
    return getUnique(phone)


def extractZipCode(var, city, state):
    var = "" + "\n".join(var.split("\n")[0:7]).upper()
    zipcodeVal = ''
    if not state:
        return ""
    zipode = re.search("(?<=" + state + "[\s,.-])(\d){5}", var)
    if zipode:
        zipcodeVal = zipode[0]
    else:
        zipcode = Zipcode.objects.filter(city__icontains=city, state__icontains=state)
        if zipode:
            return zipcode[0].zip
    return zipcodeVal


def extractCity(var, code):
    var = "" + "\n".join(var.split("\n")[0:7]).upper()
    city = ''
    if not code:
        return city
    city = re.search('([A-Z][a-zA-Z]*)(?=[,\s]*[A-Z]{2}[,\s]*\d{5}(?:-\d{4})?)', var)
    if city:
        return city.group(0).strip()
    cityVal = re.search(f"([A-Z][a-zA-Z]*)\s*,?\s*{code}\\b", var,
                        flags=re.MULTILINE | re.IGNORECASE)

    if cityVal and cityVal[0].strip() != '':
        city = re.sub('[^A-Za-z0-9\s]+', '', cityVal[0])
    else:
        countryAndState = CountryAndState.objects.filter(
            Q(name__iexact=code.upper()) | Q(abbreviation__iexact=code.upper())).values_list("abbreviation",
                                                                                             flat=True).distinct()
        if not countryAndState:
            return ""
        zipcode = Zipcode.objects.filter(state=countryAndState[0]).values_list("city", flat=True).distinct()
        for city_in in zipcode:
            city = re.search('(?<![\w\d])' + city_in + '(?![\w\d])', var, flags=re.IGNORECASE | re.MULTILINE)
            if city:
                return city.group(0).strip()
    return city


def extractState(var):
    var = "" + "\n".join(var.split("\n")[0:7]).upper()
    preposition = PrepositionBlock.objects.all().values_list('prepositions', flat=True)
    # varList = var.split(" ")
    for prepos in preposition:
        var = var.replace(f" {prepos} ", "")
    var = var.split()
    var = " ".join(var[:100])
    stateReg = ""
    data = list()
    abbrevation = CountryAndState.objects.all().exclude(country=None).values_list('abbreviation', flat=True).distinct()
    name = CountryAndState.objects.all().exclude(country=None).values_list('name', flat=True).distinct()
    data.extend(list(abbrevation))
    data.extend(list(name))
    stateReg = re.search("[\s+][A-z]{2}[,\s][\d]{4,5}", var)
    if stateReg:
        stateReg = stateReg.group(0).strip()
        return stateReg.split(" ")[0]
    for li in data:
        zipode = re.search("(?<=" + li + "[\s,.])(\d){5}", var)
        if zipode:
            return li
        li1 = f"(?<=[\s+,.]){li.upper()}(?=[\s+\n,\d])"
        stateReg = re.search(li1, var)
        if stateReg:
            stateReg = stateReg.group(0).strip()
            break
        else:
            li2 = f"(?<![\w\d]){li.upper()}(?![\w\d])"
            stateReg = re.search(li2, var)
            if stateReg:
                stateReg = stateReg.group(0).strip()
                break
    return stateReg


def extractCityByAreaCode(var, code):
    data = ["", "", "", ""]
    global is_found_from_phone
    if not code:
        return data
    var = var.split()
    var = " ".join(var[:100]).upper()
    code = code[:3]
    zipcode = Zipcode.objects.filter(areacode=int(code[0]) // 10000000).values_list('city', 'areacode', 'zip', 'state')
    if not zipcode:
        return data
    for city in zipcode:
        if city[0].upper() in var:
            is_found_from_phone = True
            return city
    return data


def extractLastJobState(var):
    var = "" + "\n".join(var.split("\n")[0:7]).upper()
    reg = re.compile("([A-z]{4,11})(?=\s|[^A-z]),\s*(AL|AK|AZ|AR|CA|CO|CT|DC|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|AB|BC|MB|NB|NL|NS|NT|NU|ON|PE|QC|SK|YT|Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Columbia|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming|Alberta|British Columbia|Manitoba|New Brunswick|Newfoundland and Labrador|Nova Scotia|Northwest Territories|Nunavut|Ontario|Prince Edward Island|Quebec|Saskatchewan|Yukon)\s", flags=re.DOTALL | re.MULTILINE | re.IGNORECASE)
    data = re.findall(reg, var)
    if data:
        location = data[0]
        zip = Zipcode.objects.filter(city__icontains=location[0], state__icontains=location[1])
        if zip:
            return [zip[0].city, zip[0].state, zip[0].zip]
        else:
            return [location[0], location[1], ""]
    else:
        return ["", "", ""]


def extractLastJobZipcode(last_job_city, last_job_state):
    if not last_job_state or not last_job_city:
        return ""
    zipcode = Zipcode.objects.filter(city=last_job_city, state__iexact=last_job_state).first()
    if zipcode:
        return zipcode.zip.title()
    return ""


def extractLastJobCity(var, last_job_state):
    var = re.sub('[^a-zA-Z0-9 \n\.]', ',', var)
    preposition = PrepositionBlock.objects.all()
    for prepos in preposition:
        var = re.sub(f"([A-z]\s){prepos}(\s[A-z])", "", var, flags=re.IGNORECASE | re.MULTILINE | re.DOTALL)
    var = "" + "\n".join(var.split("\n")[0:7])
    city = ''
    if not last_job_state:
        return ""
    cityVal = re.search("(?<=,\s)([A-Z].*?)(?=[,\s]*" + last_job_state + "[,\s]*)", var)
    if cityVal:
        city = re.sub('[^A-Za-z0-9\s]+', '', cityVal.group(1).strip()).strip().title()
        return city if len(city) <= 20 else ""
    zipcode = Zipcode.objects.filter(state=last_job_state).values_list("city", flat=True).distinct()
    for city in zipcode:
        if city.upper() in var:
            return city.title()
    city = re.sub('[^A-Za-z0-9\s]+', '', city)
    return city.title()


def extractWorkLocation(var):
    reg = re.compile("([A-z]{4,11})(?=\s|[^A-z]),\s*(AL|AK|AZ|AR|CA|CO|CT|DC|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|AB|BC|MB|NB|NL|NS|NT|NU|ON|PE|QC|SK|YT|Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Columbia|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming|Alberta|British Columbia|Manitoba|New Brunswick|Newfoundland and Labrador|Nova Scotia|Northwest Territories|Nunavut|Ontario|Prince Edward Island|Quebec|Saskatchewan|Yukon)\s", flags=re.DOTALL | re.MULTILINE | re.IGNORECASE)
    data = re.findall(reg, var)
    data = list(dict(data).items())
    return str(data)


def extractJobState(var):
    var = "" + "\n".join(var.split("\n")[7:15]).upper()
    stateReg = ""
    data = list()
    abbrevation = CountryAndState.objects.all().exclude(country=None).values_list('abbreviation', flat=True).distinct()
    name = CountryAndState.objects.all().exclude(country=None).values_list('name', flat=True).distinct()
    data.extend(list(name))
    data.extend(list(abbrevation))

    for li in data:
        li = f"[\s+,.]{li}[\s+\n,]"
        stateReg = re.search(li, var)
        if stateReg:
            stateReg = stateReg.group(0).strip()
            break
    return stateReg.title()


def extractAddress(var, city):
    var = "" + "\n".join(var.split("\n")[0:7]).upper()
    if not city:
        return ""
    address = ''
    addressReg = '[\s,].+?(?=' + city.upper() + ')'
    add = re.search(addressReg, var)
    if add:
        address = add.group(0).strip()
    return address.title()[-20:]


def extractExperience(var):
    experience = Experience.objects.values_list('keyword', flat=True).distinct()
    finalData = []
    for experiance in experience:
        add = re.search('(?<=' + experiance + ").*", var, flags=re.IGNORECASE | re.MULTILINE | re.DOTALL)
        if add:
            return add.group(0)
    return "\n".join(finalData)


def extrackLinkIn(var):
    extract = 'not given'
    p = re.compile('(http(s)?:\/\/)?([\w]+\.)?linkedin\.com\/.*(?<=[a-z0-9])')
    link = re.search(p, var)
    if link:
        extract = link.group(0)
    return extract


def extractWorkStatus(var):
    var = var.replace("\n\n", "\n")
    var = "" + "\n".join(var.split("\n")[0:10]).upper()
    workList = WorkAuthorizationStatus.objects.values('data', 'code')
    work = list(WorkAuthorizationStatus.objects.values_list('code', flat=True).distinct())
    Work_Status = '(?<=Work Status:\s).*(?!,|$)'
    workstatus = re.search(Work_Status, var, re.IGNORECASE)
    if workstatus:
        return workstatus
    Work_Status = '(?<=Work Authorization:\s).*(?!,|$)'
    workstatus = re.search(Work_Status, var, re.IGNORECASE)
    if workstatus:
        return workstatus
    for auth in work:
        autLi = f"(?<![\w\d]){auth.upper()}(?![\w\d])"
        authVal = re.search(autLi, var)
        if authVal:
            return authVal.group(0)
    for dict in workList:
        reg = dict['data'].replace(",", "?.*?")
        workAuth = re.search(reg, var, re.IGNORECASE)
        if workAuth:
            return dict['code']


def Relocate(var):
    relocate = ''
    Relocate = '(?<=Relocate:\s).*(?!,|$)'
    add = re.findall(Relocate, var, re.IGNORECASE)
    for i in add:
        relocate = i
    return relocate


def SecurityClearance(var):
    securityClearance = ''
    SC = '(?<=Security Clearance:\s).*(?!,|$)'
    add = re.findall(SC, var, re.IGNORECASE)
    for i in add:
        securityClearance = i
    return securityClearance


def extractTechnicalSkill(var):
    skills = skill.objects.all().values_list('name', flat=True).distinct('name')
    return [ele for ele in skills if (ele in var)]


def extractCurrentCareer(var):
    data = set()
    Current_Career = '(?<=Current Career Level:\s).*(?!,|$)'
    add = re.findall(Current_Career, var, re.IGNORECASE)
    if add:
        for i in add:
            data.add(i)
        return ''.join(data)
    else:
        return ""


def extractTargetJob(var):
    data = set()
    Target_Job = '(?<=Target Job Title:\s).*'
    job = re.findall(Target_Job, var, re.IGNORECASE)
    if job:
        for i in job:
            data.add(i)
        return ''.join(data)
    else:
        return ""


def extractSelectedLocation(var):
    Occupation = "(?s)(?<=Selected Locations:).*?(?=Relocate)"
    add = re.search(Occupation, var)
    if add:
        return add.group(0).strip().replace('\n', '').replace("  ", ',').replace(",,", ",").replace('--', '')
    return ""


def extractWillingnessToTravel(var):
    data = set()
    WillingnessToTravel = '(?<=Willingness to travel:\s).*'
    location = re.findall(WillingnessToTravel, var, re.IGNORECASE)
    if location:
        for i in location:
            data.add(i)
        return ''.join(data)
    else:
        return ""


def extractOccupation(var):
    Occupation = "(?s)(?<=Occupation:).*?(?=Target)"
    add = re.search(Occupation, var)
    if add:
        return add.group(0).strip().replace('\n', '').replace("  ", ',').replace(",,", ",")
    return ""


def createDocuments(dict_data):
    doc = Document()
    doc.add_heading(dict_data['name'])
    doc.add_paragraph("==========================================================================")
    doc.add_paragraph(dict_data('data'))
    doc.save(dict_data['name'])
    return


def extractBody(var):
    data = ""
    Resume = '(?s)(?<=Resume Value:).*?(?=Experience  BACK TO TOP)'
    add = re.findall(Resume, var, re.IGNORECASE)
    for i in add:
        data += i.replace("\n ", " ")
    return data


def getUnique(val):
    if not val:
        return val
    data = []
    for i in val:
        if i not in data:
            data.append(i)
    return data

def filter_email(val):
    if len(val) > 0:
        return True
    return False


def setVersion(new_data, emails, user):
    d = difflib.Differ()
    ver = 1
    duplicate = 0
    s = ""
    emails = [x for x in emails if len(x) > 0]
    if emails:
        for email in emails:
            resume = cache.get(f"{user.uid}#{email}")
            if not resume:
                resume = UserInformation.objects.filter(Q(email__in=emails) | Q(secondary_email__in=emails), upload_by=user).last()
                if resume:
                    resume = resume.original_data
                else:
                    cache.set(f"{user.uid}#{email}", resume)
                    return {'ver': ver, 'duplicate': duplicate, "change_data": s}
            percentage = find_difference(new_data, resume)
            if round(percentage, 2) <= 0.80:
                difference = semantic_diff_v2(new_data, resume)
                for d in difference:
                    t = d["type"]
                    sim = d["similarity"]
                    if t == "modified":
                        s = f"\n[MODIFIED] sim={sim:.2f}\n"
                        s += f'DOC1:\n{d["doc1_sentence"]}\n DOC2:\n {d["doc2_sentence"]} \n highlight:\n {d["highlight"]}'
                    elif t == "removed":
                        s = f"\n[REMOVED] (best similarity={sim:.2f})\n"
                        s += f'DOC1: \n{d["doc1_sentence"]}'
                    elif t == "added":
                        s = f"\n[ADDED]\n"
                        s += f'DOC2: \n{d["doc2_sentence"]}'
                ver += 1
            else:
                duplicate = 1
    return {'ver': ver, 'duplicate': duplicate, "change_data": s}
