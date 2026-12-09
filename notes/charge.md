# La charge : forme, fatigue, fraîcheur

## Les trois courbes

La charge d'un jour est la somme de ses séances. Trois courbes, calculées par `calculer_charge` dans `trainrev/saison.py` :

- **la forme** : moyenne exponentielle de la charge sur 42 jours (CTL dans TrainingPeaks) ;
- **la fatigue** : la même sur 7 jours (ATL) ;
- **la fraîcheur** : forme − fatigue (TSB). Elle est négative pendant un bloc chargé et remonte quand la charge baisse.

Chaque jour, la forme fait 1/42 du chemin vers la charge du jour :

```
forme(j) = forme(j−1) + (charge(j) − forme(j−1)) / 42
```

La fatigue suit la même formule avec 7. En pandas : `ewm(alpha=1/42, adjust=False)`.

Deux détails :
- les jours sans séance comptent, avec une charge de 0 : sinon la forme ne descendrait pas pendant un trou ;
- l'export commence au 01.01 : la forme part de 0 et elle est sous-estimée en janvier et février.

## Pourquoi en heures

Le TSS dépend d'un seuil réglé pour chaque sport, et il en dépend au carré. Dans mon export :

- **course** : le seuil est mal réglé. IF médian de 1,12, et 1,09 même sur les courses titrées « easy » ou « endurance » ;
- **natation** : IF médian de 1,00, 0,99 sur les 25 natations titrées « endurance » et 1,02 sur les 11 titrées « tech ». Des séances faciles au seuil, ce n'est pas crédible : le TSS de natation est douteux. Cause probable : une allure seuil mal réglée, que je n'ai pas vérifiée ;
- **séances sans TSS** : 54 séances (28,9 h) n'en ont pas, et compteraient pour 0.

Je mesure donc la charge en heures : elles ne dépendent d'aucun seuil. Le Bol d'Or est mis à part, comme pour le volume. La forme est multipliée par 7 pour se lire en heures par semaine : maximum de 14,3 h le 05.08, 9,6 h le 08.12.

Ce que je perds : l'intensité. Une heure facile pèse autant qu'une heure dure.

## Ce que le TSS fausse

Pour comparaison, la même charge avec le TSS de TrainingPeaks tel quel : forme maximale de 134,3 le 05.06, 91,0 le 08.12.

| Sport | Part des heures | Part du TSS |
|---|---|---|
| Vélo | 49,1 % | 31,1 % |
| Natation | 23,0 % | 29,9 % |
| Course | 20,3 % | 37,1 % |
| Renforcement | 5,5 % | 1,9 % |
| Autre | 2,2 % | 0,0 % |

La course pèse 37,1 % du TSS pour 20,3 % des heures, le vélo 31,1 % pour 49,1 %. Comme le seuil de course est trop lent, une bonne partie de cet écart vient d'un TSS de course gonflé, pas d'une vraie différence d'intensité. La figure en TSS surestime donc la charge des périodes avec beaucoup de course : c'est pour ça que la figure retenue est en heures.
