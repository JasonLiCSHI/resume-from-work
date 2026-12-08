# Resume from Work

[English](README.md) | [中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | **Français** | [Deutsch](README.de.md)

> **Transformez le travail que vous avez déjà accompli en un CV que vous pouvez assumer, et adaptez-le à chaque poste sans repartir de zéro.**

[![GitHub stars](https://img.shields.io/github/stars/JasonLiCSHI/resume-from-work?style=social)](https://github.com/JasonLiCSHI/resume-from-work/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

La partie la plus difficile d'un CV n'est pas le modèle, mais de se souvenir de ce qui comptait, de savoir ce que l'on peut honnêtement revendiquer et de repérer quelles expériences correspondent à l'offre. Cette Skill rassemble les expériences dispersées entre anciens CV, notes personnelles, Git et, en option, des outils de suivi de tickets. Elle indique si chaque exigence est **étayée, partiellement couverte ou encore sans preuve**, puis rédige uniquement à partir de vos contributions personnelles confirmées. Elle n'invente pas de chiffres et ne présente pas les résultats d'équipe comme des résultats individuels.

## Utilisation en trois étapes

1. **Organiser ce que vous avez fait** : partez de votre CV existant, de notes ou d'une liste d'expériences confirmées. Si besoin, consultez Git ou des tickets optionnels pour vérifier ce qui relève de vous et quels en étaient les résultats.
2. **Comprendre le poste** : fournissez la fiche de poste, un lien public ou simplement le rôle visé. Si aucune fiche n'est fournie, les déductions sont clairement signalées.
3. **Rédiger une version plus pertinente** : sélectionnez et ordonnez les expériences pour ce rôle, et obtenez des brouillons en chinois et en anglais. Les points à vérifier figurent dans une page de relecture privée.

**Le gain : moins de travail répétitif et une correspondance avec le poste plus claire et plus honnête, sans ajouter un éditeur de modèles complexe.**

Copiez le [dossier `resume-from-work`](.github/skills/resume-from-work) dans un client compatible avec Agent Skills pour l'essayer avec des données fictives. Vos dépôts privés et tickets sont lus dans votre terminal local ; les tickets sont facultatifs. Sans jeton ni ticket, vous pouvez toujours utiliser votre CV, vos notes et Git. Par défaut, le résultat est en Markdown et en HTML une colonne prêt à imprimer localement. Consultez le [guide de collecte](.github/skills/resume-from-work/references/collection.md) pour les étapes détaillées.

## Facultatif : continuer avec AI Job Search

La passerelle optionnelle crée et relit uniquement localement une annexe de preuves. Ce projet n'envoie aucune donnée et ne modifie pas les profils d'AI Job Search. La commande `/setup` d'[AI Job Search](https://github.com/ai-job-search-dev/ai-job-search) importe le `.tex` relu depuis `documents/cv/`, mais écrit les données personnelles du candidat dans des fichiers de profil suivis par Git. Utilisez une copie de travail privée et ne publiez jamais de données de candidat dans un dépôt ou un fork public. Après `/setup`, vous pouvez utiliser les commandes existantes `/apply`, `/interview` et `/outcome` d'AI Job Search. Ce sont des commandes du projet amont ; ce projet ne fournit ni recherche d'emploi, ni suivi de candidatures, ni validation de PDF, ni automatisation d'entretiens, et il n'est ni affilié ni approuvé par AI Job Search. Voir les [garanties et commandes de passerelle](.github/skills/resume-from-work/references/tailoring.md).

## Architecture

Collecteur Git → graphe de code local optionnel en SQLite → l'agent relie les expériences confirmées au poste visé → le moteur de rendu local génère le CV et une page de relecture séparée. **Aucun MCP externe requis, aucun thème tiers téléchargé ; les données de résultats incertaines doivent être confirmées par vous, jamais complétées par des suppositions.**

Mettez une étoile, testez l'exemple fictif et dites-nous quelle étape vous aide le plus et ce qu'il faudrait améliorer.

Ce dépôt est sous licence MIT. Cette licence s'applique uniquement à ce projet, et non à AI Job Search.
