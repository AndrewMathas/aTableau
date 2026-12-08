[![version](https://img.shields.io/github/v/tag/AndrewMathas/aTableau?color=success&label=aTableau)](https://github.com/AndrewMathas/aTableau/releases/)
[![CTAN](https://img.shields.io/ctan/v/atableau?color=blue)](https://ctan.org/pkg/atableau)
[![LPPL](https://img.shields.io/github/license/note286/xduts?style=flat-square)](https://www.latex-project.org/lppl/)
![GitHub Release Date](https://img.shields.io/github/release-date/AndrewMathas/atableau?label=released&color=red)

# **aTableau** - Change log

## Version 2.3.2 - 2026-?

- Adds the `multi` to apply **aTableau** keys to component pictures in multishapes
- Adds the `separator style` to apply TikZ styling to the separators between components in multishapes
- Adds support for tagged PDF files: the `tagging`, `alt`, `actualtext` and `artifact` keys, with default alternative text for every picture
- Fixes the dotted line on the right-hand side of `dotted rows` when the first dotted row is empty
- Speeds up drawing tableaux and diagrams by 10-20%, and abacuses by about 5%, by computing coordinates using dimensions and caching the coordinate offsets
- Adds tests for PDF tagging to `test_atableau.py` (option `-T`)

## Version 2.3.1 - 2026-10-02

- Adds the `bricked` key to allow Young bricks to be used in ordinary tableaux
- Allows Young walls to be used with the four tableaux conventions
- Fixes an alignment bug for cover and skew boxes
- Improved indexing in **aTableau** manual

## Version 2.3.0 - 2026-08-25

- Adds the `\YoungWall` command for drawing Young Walls
- Adds the `pyramid` key for drawing pyramid tableaux
- Adds the `reverse` key for reversing the column order
- Adds a plethysm example
- Allows the `label` key to be used with abacuses
- Fixes a bug when using `entries=columns` for skew shapes
- Improves speed for creating some pictures by using \tl_build\_\*
- Updates the `make_release` script so that it now runs a series of checks to ensure that the package is ready for release

## Version 2.2.2 - 2026-06-30

- Adds `entries=ladders` for ladder numbers in diagrams
- Fixes a bug with the `beads` key, so that empty runners now work as advertised when abacuses are specified by their quotients
- Removes dependence on the `atableau.ini` file

## Version 2.2.1 - 2026-06-02

- Allows arbitrary TikZ coordinates to be used to position **aTableau** pictures inside `tikzpicture` environments
- Allows `colour theme` to define a custom colour theme
- Allows `cover` key to now be used with multishapes
- Allows `entries=last` to be used with skew shapes
- Adds `entries=columns` and `entries=rows`
- Adds image diffs to the testing framework
- Reads metadata directly from the `atableau.ini` file
- Updates tableaux naming conventions

## Version 2.2.0 - 2025-10-10

- Allows _generalised ribbon tableaux_ with `c`, `C`, `r` and `R` specifications
- Allows _complex styles_ in abacuses and tableaux to be entered as `[...]`, instead of `[{...}]`
- Allows abacuses to be specified by _quotients_
- Adds optional _overlay specifications_ for use with **beamer**
- Adds the `\NewATableauCommand` command for creating custom **aTableau** commands
- Adds the `beads` key for setting the number of beads on an abacus
- Adds the `colour theme` key, which gives a choice of three colour schemes
- Adds the `colours` key, which sets a cyclic list of fill colours for tableaux
- Adds the `cover` key for covering tableaux and diagrams
- Adds the `framed` key for framing abacuses
- Adds the `rotate` key for rotating **aTableau** pictures
- Adds the `row labels` key to add row labels to an abacus
- Adds the `shape` key for setting the shape of a `\RibbonTableau`
- Adds the `traditional` key for traditional abacuses, with rods and beads
- Adds error messages when an **aTableau** command is not properly contained inside a `tikzpicture` environment
- Adds a testing framework using the examples from the manual
- Fixes a bug in the `beta numbers` key for abacuses
- Makes many improvements and corrections to the manual

## Version 2.1.1 - 2025-02-14

- Fixes expansion issue with `ribbon box` and friends
- Fixes licensing issues identified by CTAN

## Version 2.1.0 - 2025-01-24

- Adds support for using **aTableau** commands as subscripts and superscripts
- Adds warnings about using older versions of LaTeX3

## Version 2.0.0 - 2025-01-22

- Rewrites package from scratch using LaTeX3
- Adds a key-value interface for the picture options
- Adds support for the different tableau and abacus conventions
- Adds stars and styles to tableaux, diagrams, and abacuses
- Adds `\RibbonTableau`, `\Multidiagram` and `\Multitableau` commands
- Allows commands to be used both in and outside `tikzpicture` environments
- Allows TikZ styles to be applied to tableau and abacus entries

## Version 1.0.0 - 2023-10-06

- Initial version
- Implements Young diagrams, tabloids, tableaux, shifted tableaux, russian tableaux, abacuses
