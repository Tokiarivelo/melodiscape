# Thor chibi — test de la méthode « photo → chibi 3D »

| Étape du plan | Fait ? | Détail |
|---|---|---|
| 1. Préparer la photo | Oui | Détourage rembg (le JPEG contenait un faux damier) |
| 2. Fiche de personnage | Oui | `character.yaml` |
| 3. Planche multi-vues | Non | Pas de générateur d'images ici : dos et profils inventés par l'IA |
| 4. Reconstruction IA | Oui | TripoSR (MIT), CPU, 35 s, 125 k faces, couleurs par sommet ; fichier brut conservé |
| 5. Inspection / correction Blender | Oui | Rapport auto ; trous bouchés ; projection de la photo sur la face visible, texture 2048 px |
| 6. Export | Oui | `thor.glb` (texturé), `thor_120mm.stl` (fermé), `thor.blend` |

## Critères d'acceptation (§ 5)

| Critère | Résultat |
|---|---|
| Reconnaissable par rapport à la photo | Oui de face / trois-quarts (silhouette IoU 0,937, plafond de l'outil ≈ 0,94) |
| Coiffure et vêtements fidèles | Casque, cornes, cheveux, cape, disques, marteau présents ; mèches et plis peu profonds |
| Vues cohérentes face / profil / dos | Même personnage ; dos inventé (une seule photo) |
| Aucun défaut majeur en rotation | Dos du casque lisse et grisâtre, cape simplifiée |
| Mains, pieds, accessoires propres | Marteau et bottes corrects ; doigts non détaillés |
| S'ouvre dans Blender, volume complet | Oui |
| Normales cohérentes | Oui (0 arête incohérente) |
| Maillage fermé et manifold (STL) | Oui : 0 arête non-manifold, 0 bord ouvert |
| Échelle | 120 mm de haut (71,9 × 94,1 × 120 mm) |
| Test en slicer | Non fait (pas de slicer ici) |
| Animation (retopo, UV, rig) | Non fait : hors périmètre du test |

## Comparaison des générateurs (§ 4)
Un seul générateur testé (TripoSR local). Meshy, Rodin et Tripo cloud demandent une clé API payante de l'utilisateur.
