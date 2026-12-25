# What's Training recipe data

Data of the What's Training addon by Sveng (MIT licence, see `LICENSE`). `VERSION` holds the version the files were copied from. When you copy newer files, take the number from the `## Version` line of the installed `WhatsTraining.toc` and write it there; the build reads it from that file.

- `Camelot/`: the twelve Forever recipe tables, copied unchanged from the installed addon (`Interface\AddOns\WhatsTraining\Crafting\Recipes\Camelot\`). The build tools read them for the skill needed to learn each recipe, how it is taught, and what else it asks for: a specialisation, a reputation, Merchant's Favor or one side.
- `RecipeSources/`: the thirteen Forever source tables of its companion addon What's Training: Recipe Sources (same author, same version, same licence), copied unchanged from `Interface\AddOns\WhatsTraining_RecipeSources\Camelot\`. `Data.lua` numbers every creature, object and container; the other files say for each recipe which of them teach, sell or hold it. The build tools read them for the trainers who really teach a recipe, and for the names of chests, packages and quests.
