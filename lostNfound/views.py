from django.shortcuts import get_object_or_404, render
from django.http import HttpResponse, HttpResponseBadRequest
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST
from django.utils.dateparse import parse_date
from .models import Item, Claim, Person
from django.utils import timezone
from sklearn.feature_extraction.text import TfidfVectorizer

# Create your views here.

def similarity(d1,d2):
    try:
        tfidf = TfidfVectorizer().fit_transform([d1, d2])
    except ValueError:
        return 0.0
    ps = tfidf * tfidf.T
    s = ps[0,1]
    return float(s)

def distance(word1,word2):
    len_1=len(word1)
    len_2=len(word2)
    if not len_1 or not len_2:
        return 0 if len_1 == len_2 else 1
    x =[[0]*(len_2+1) for _ in range(len_1+1)]#the matrix whose last element ->edit distance
    for i in range(0,len_1+1): #initialization of base case values
        x[i][0]=i
    for j in range(0,len_2+1):
        x[0][j]=j
    for i in range (1,len_1+1):
        for j in range(1,len_2+1):
            if word1[i-1]==word2[j-1]:
                x[i][j] = x[i-1][j-1]
            else :
                x[i][j]= min(x[i][j-1],x[i-1][j],x[i-1][j-1])+1
    d = x[i][j]
    d = d - abs(len_1-len_2)
    d = d/min(len_1,len_2)
    return d


def count_similar(k1,k2):
    L1 = k1.split(",")
    L2 = k2.split(",")
    count = 0
    l1 = len(L1)
    l2 = len(L2)
    i = 0
    j = 0
    while i<l1 and j<l2:
        if L1[i] > L2[j]:
            j += 1
        elif L1[i] < L2[j]:
            i += 1
        else:
            count += 1
            i += 1
            j += 1
    return count

def straighten(keywords):
    k = keywords.lower()
    k = k.split(",")
    k = [s.strip() for s in k]
    k = set(k)
    k = list(k)
    k.sort()
    keywords = ",".join(k)
    return keywords

@require_GET
def search(request):
    return render(request,"lostNfound/search.html",{})

@require_GET
def index(request):
    return render(request,"lostNfound/index.html",{})

@require_GET
def item(request,item_id):
    i = get_object_or_404(Item, pk=item_id)
    return render(request, "lostNfound/item.html", {"i":i})

@require_GET
def see_claim(request,item_id,claim_id):
    i = get_object_or_404(Item, pk=item_id)
    c = get_object_or_404(i.claim_set, pk=claim_id)
    return render(request,"lostNfound/see_claim_detail.html",{"i":i,"c":c})

@require_GET
def see_Claim(request,claim_id):
    c = get_object_or_404(Claim, pk=claim_id)
    return render(request,"lostNfound/see_claim_items.html",{"c":c})

@require_GET
def see_Person(request,person_id):
    person = get_object_or_404(Person, pk=person_id)
    return render(request,"lostNfound/see_Person.html",{"p":person, "login":False})

@require_POST
def login(request):
    username = request.POST.get("username", "").strip()
    password = request.POST.get("password", "")
    if not username:
        return HttpResponse("Please enter the username.")
    people = list(Person.objects.filter(username=username))
    if not people:
        return HttpResponse("This username is not registered")
    if not password:
        return HttpResponse("Please enter the password.")
    matching_people = [person for person in people if person.check_password(password)]
    if not matching_people:
        return HttpResponse("Incorrect Password")
    if len(matching_people) != 1:
        return HttpResponse("More than 1 users with same username and password.")
    return render(request,"lostNfound/see_Person.html",{"p":matching_people[0], "login":True})

@require_GET
def claim(request, item_id):
    i = get_object_or_404(Item, pk=item_id)
    return render(request,"lostNfound/claim.html",{"i":i})

@require_GET
def Request(request):
    return render(request,"lostNfound/Request.html",{})

@require_GET
def initiate_dissolve(request, item_id):
    i = get_object_or_404(Item, pk=item_id)
    return render(request,"lostNfound/initiate_dissolve.html",{"i":i})

@require_GET
def Registration(request):
    return render(request,"lostNfound/Registration.html",{})

@require_GET
def file_report(request, criminal_id):
    criminal = get_object_or_404(Person, pk=criminal_id)
    return render(request,"lostNfound/Report.html",{"criminal":criminal})

@require_POST
def report(request):
    criminal = request.POST.get("criminal", "")
    reportee = request.POST.get("reportee", "")
    password = request.POST.get("password", "")
    description = request.POST.get("description", "")
    if (not criminal) or (not reportee) or (not password) or (not description) :
        return HttpResponse("Please complete the form. Every field is necessary.")
    criminal = Person.objects.filter(username=criminal).first()
    if criminal is None:
        return HttpResponse("The person you want to report doesn't exist")
    reportee = Person.objects.filter(username=reportee).first()
    if reportee is None:
        return HttpResponse("Your username is not registered.")
    if not reportee.check_password(password):
        return HttpResponse("Incorrect password.")
    if request.POST.get("make"):
        report = reportee.reports.create(
            criminal = criminal,
            description = description,
        )
        return HttpResponse("The report has been made. You can view it on your dashboard. Dont worry. Noone else will be be able to see the report.")
    elif request.POST.get("clear"):
        reportee.reports.filter(criminal=criminal).delete()
        return HttpResponse("The report has been cleared. Check your dashboard to see if it is reflected.")
    return HttpResponseBadRequest("Choose whether to make or clear the report.")

@require_POST
def search_result(request):
    sus_name=request.POST.get("name", "")
    sus_owner=request.POST.get("owner", "")
    sus_date=request.POST.get("date", "")
    sus_keywords=request.POST.get("keywords", "")
    sus_location=request.POST.get("location", "")
    sus_description=request.POST.get("description", "")
    if request.POST.get("items"):
        L = Item.objects.all()
        isclaim = False
    elif request.POST.get("claims"):
        L = Claim.objects.all()
        isclaim = True
    else:
        return HttpResponse("error")
    if sus_name:
        sus_name = sus_name.lower()
        for token in sus_name.split():
            L = L.filter(name__icontains=token)
    if sus_date:
        search_date = parse_date(sus_date)
        if search_date is None:
            return HttpResponseBadRequest("Enter a valid date.")
        L = L.filter(date__lte=search_date)
    if sus_owner:
        sus_owner = sus_owner.lower()
        for token in sus_owner.split():
            L = [i for i in L if (token in i.person.name.lower().split())]
    if sus_keywords:
        sus_keywords = straighten(sus_keywords)
        threshold = len(sus_keywords.split(",")) * 0.5
        L = [i for i in L if count_similar(i.keywords,sus_keywords) >= threshold]
    if sus_location:
        sus_location = sus_location.lower().split(",")
        newL = []
        for i in L:
            location = i.location.lower().split(",")
            for loc in location:
                good = False
                for sloc in sus_location:
                    if distance(loc,sloc) < 0.3:
                        good = True
                        break
                if good:
                    newL.append(i)
                    break
        L = newL
    if sus_description:
        threshold = 0.5
        L = [i for i in L if similarity(sus_description,i.description) >= threshold]

    context = {"L":L,"isclaim":isclaim}
    return render(request, "lostNfound/search_result.html",context)

@require_POST
def dissolve_Request(request):
    item_id=request.POST.get("id", "")
    password=request.POST.get("password", "")
    if not item_id:
        return HttpResponseBadRequest("Please enter the item id.")
    i = get_object_or_404(Item, pk=item_id)
    return HttpResponse(i.dissolve(password))

@require_POST
def dissolve_claim(request):
    item_id = request.POST.get('item_id', '')
    claim_id = request.POST.get('claim_id', '')
    password = request.POST.get('password', '')
    if not item_id:
        return HttpResponseBadRequest("please write the item id in the form")
    if not claim_id:
        return HttpResponseBadRequest("please write the claim_id in the form")
    i = get_object_or_404(Item, pk=item_id)
    if request.POST.get("dissolve"):
        c = get_object_or_404(i.claim_set, pk=claim_id)
        return HttpResponse(c.dissolve(password))
    return HttpResponse(i.unlink(claim_id,password))

@require_POST
def make_Request(request):
    password=request.POST.get("password", "")
    username=request.POST.get("username", "").strip()
    if not password:
        return HttpResponse("Please enter the password. <br> It helps us make sure someone else won't dissolve your request accidently.")
    if not username:
        return HttpResponse("Please enter your username")
    people = list(Person.objects.filter(username=username))
    if not people:
        return HttpResponse("You are not registered!")
    matching_people = [person for person in people if person.check_password(password)]
    if not matching_people:
        return HttpResponse("Wrong password!")
    if len(matching_people) != 1:
        return HttpResponse("More than 1 users with same passwords. This shouldn't be happening")
    person = matching_people[0]
    keywords = request.POST.get("keywords", "")
    keywords = straighten(keywords)
    today = timezone.now().date()
    raw_date = request.POST.get("date", "")
    date = parse_date(raw_date) if raw_date else today
    if date is None:
        return HttpResponseBadRequest("Enter a valid date.")
    if date > today:
        return HttpResponse("Please enter a valid date ....and don't live in the future =)")
    if request.POST.get("item"):
        if (today - date).days > 4*365:
            return HttpResponse("We don't expect anyone to find something that you lost more than 4 years ago.")
        if person.item_set.count() >= 50 :
            return HttpResponse("You cannot make more requests. Please remove one of the requests by your name to make more.")
        i = person.item_set.create(
            name=(request.POST.get("name", "") or "unknown").lower(),
            date=date,
            description=request.POST.get("description", ""),
            keywords=keywords,
            image=request.POST.get("image", "") or "/media/default.png",
            location=request.POST.get("location", "") or "unknown",
        )
        i.save()
        return HttpResponse("Your request has been made. View it <a href='"+reverse("lostNfound:item", args=[i.id])+"'>here</a>.")
    elif request.POST.get("claim"):
        if person.claim_set.count() >= 50 :
            return HttpResponse("You cannot make more claims. Please remove one of them by your name to make more.")
        c = person.claim_set.create(
            name=(request.POST.get("name", "") or "unknown").lower(),
            date=date,
            description=request.POST.get("description", ""),
            keywords=keywords,
            image=request.POST.get("image", "") or "/media/default.png",
            location=request.POST.get("location", "") or "unknown",
        )
        c.save()
        return HttpResponse("Your claim has been made. View it <a href='"+reverse("lostNfound:see_Claim", args=[c.id])+"'>here</a>.")
    return HttpResponseBadRequest("Choose whether to create an item or a claim.")

@require_POST
def make_claim(request, item_id):
    i = get_object_or_404(Item, pk=item_id)
    username=request.POST.get("username", "").strip()
    password=request.POST.get("password", "")
    if not username :
        return HttpResponse("Please tell us your username.")
    if not password :
        return HttpResponse("Please enter a password")
    people = list(Person.objects.filter(username=username))
    if not people:
        return HttpResponse("You are not registered!")
    matching_people = [person for person in people if person.check_password(password)]
    if not matching_people:
        return HttpResponse("Wrong password!")
    if len(matching_people) != 1:
        return HttpResponse("More than 1 users with same passwords. This shouldn't be happening")
    person = matching_people[0]
    existing_claims = i.claim_set.filter(person=person)
    if existing_claims.count() >= 10:
        return HttpResponse("You have already made many claims. You need to delete one of them first.")
    if request.POST.get("make"):
        keywords=request.POST.get("keywords", "")
        keywords = straighten(keywords)
        today = timezone.now().date()
        raw_date = request.POST.get("date", "")
        date = parse_date(raw_date) if raw_date else today
        if date is None:
            return HttpResponseBadRequest("Enter a valid date.")
        if date.year < 2000:
            return HttpResponse("Year less than 2000.")
        if date > today:
            return HttpResponse("Please enter a valid date ....and don't live in the future =)")
        c = person.claim_set.create(
            name=i.name,
            date=date,
            description=request.POST.get("description", ""),
            keywords=keywords,
            image=request.POST.get("image", "") or "/media/default.png",
            location=request.POST.get("location", "") or "unknown",
        )
        c.save()
        i.claim_set.add(c)
        return HttpResponse("Your claim has been made. View it <a href='"+reverse("lostNfound:see_claim", args=[i.id, c.id])+"'>here</a>.")
    elif request.POST.get("link"):
        claim_id = request.POST.get("claim_id", "")
        if not claim_id:
            return HttpResponse("please enter the claim id")
        c = get_object_or_404(Claim, pk=claim_id)
        if c.person_id != person.id:
            return HttpResponse("You have never made this claim. Make sure the id is typed correctly.")
        i.claim_set.add(c)
        return HttpResponse("done")
    else:
        return HttpResponse("error")

@require_POST
def Register(request):
    username = request.POST.get('username', '').strip()
    name = request.POST.get('name', '') or "unknown"
    password = request.POST.get('password', '')
    password_conf = request.POST.get("password_conf", "")
    contact = request.POST.get('contact', '') or "unknown"
    email = request.POST.get('email', '') or "unknown"
    address = request.POST.get('address', '') or "unknown"
    image = request.POST.get('image', '') or "/media/default.png"
    if not username:
        return HttpResponse("Please type your username")
    if Person.objects.filter(username=username).count():
        return HttpResponse("This username is already taken.")
    if not password:
        return HttpResponse("Please enter the password")
    if password != password_conf:
        return HttpResponse("Please retype the password correctly")
    person = Person(
        username=username,
        name=name,
        contact=contact,
        email=email,
        image=image,
        address=address,
    )
    person.set_password(password)
    person.save()
    return HttpResponse("You are Registered! View yourself <a href='"+reverse("lostNfound:see_Person", args=[person.id])+"'>here</a>.")
