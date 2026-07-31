from django.db import models

# Create your models here.
class Tournament(models.Model):

    title=models.CharField(max_length=100)

    prize=models.IntegerField()

    tournament_date=models.DateField()

    max_players=models.IntegerField()

    description=models.TextField()

    image=models.ImageField(upload_to="tournament")