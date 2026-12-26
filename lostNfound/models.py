from django.db import models
from django.utils import timezone
from django.contrib.auth.hashers import check_password, identify_hasher, make_password
from django.conf import settings
from django.utils.crypto import constant_time_compare

# Create your models here.

def _media_image_url(image):
    if image in {"default.png", "media/default.png"}:
        return f"{settings.MEDIA_URL}default.png"
    return image


class Person(models.Model):
    username = models.CharField(max_length=100,default="")
    name = models.CharField(max_length=100,default="unknown")
    password = models.CharField(max_length=100,default="X")
    contact = models.CharField(max_length=100,default="unknown")
    email = models.CharField(max_length=1000,default="unknown")
    image = models.TextField(max_length=1000,default="default.png")
    address = models.TextField(max_length=500,default="unknown")

    def set_password(self, raw_password):
        self.password = make_password(raw_password)

    def check_password(self, raw_password):
        try:
            identify_hasher(self.password)
        except ValueError:
            if not constant_time_compare(raw_password, self.password):
                return False
            self.set_password(raw_password)
            self.save(update_fields=["password"])
            return True
        return check_password(raw_password, self.password)

    @property
    def image_url(self):
        return _media_image_url(self.image)

    def __repr__(self):
        return self.username

class Item(models.Model):
    person = models.ForeignKey(Person, on_delete=models.CASCADE,default="")
    name = models.CharField(max_length=50)
    date = models.DateField(default=timezone.now)
    keywords = models.CharField(max_length=100,default="")
    description = models.TextField(default="")
    image = models.TextField(max_length=1000,default="default.png")
    location = models.CharField(max_length=1000, default="")
    @property
    def image_url(self):
        return _media_image_url(self.image)
    def __repr__(self):
        return self.name
    def unlink(self,claim_id,password):
        if not self.person.check_password(password):
            return "wrong password"
        try:
            c = self.claim_set.get(pk=claim_id)
        except:
            return "this claim isn't for the item"
        try:
            self.claim_set.remove(c)
            self.save()
            return "done"
        except:
            return "error"
    def dissolve(self,password):
        if not self.person.check_password(password):
            return "wrong password"
        try:
            for c in self.claim_set.all():
                c.items.remove(self)
                c.save()
            self.delete()
            return "done"
        except:
            return "error"

class Claim(models.Model):
    person = models.ForeignKey(Person, on_delete=models.CASCADE,default="")
    items = models.ManyToManyField(Item)
    name = models.CharField(max_length=50,default="unknown")
    date = models.DateField(default = timezone.now)
    keywords = models.CharField(max_length=100,default="")
    description = models.TextField(default="")
    image = models.TextField(max_length=1000,default="default.png")
    location = models.CharField(max_length=1000, default="")
    @property
    def image_url(self):
        return _media_image_url(self.image)
    def __repr__(self):
        return self.name
    def unlink(self,item_id,password):
        if not self.person.check_password(password):
            return "wrong password"
        try:
            i = self.items.get(pk=item_id)
        except:
            return "this claim isn't for the item"
        try:
            self.items.remove(i)
            self.save()
            return "done"
        except:
            return "error"
    def dissolve(self,password):
        if not self.person.check_password(password):
            return "wrong password"
        try:
            for i in self.items.all():
                i.claim_set.remove(self)
                i.save()
            self.delete()
            return "done"
        except:
            return "error"

class Report(models.Model):
    criminal = models.ForeignKey(Person, on_delete=models.CASCADE,default="",related_name="crimes")
    reportee = models.ForeignKey(Person, on_delete=models.CASCADE,default="",related_name="reports")
    description = models.TextField(max_length=1000,default="")
    date = models.DateTimeField(default = timezone.now)
    def __repr__(self):
        return self.reportee.name + " reported " + self.criminal.name + " on " + str(self.date)