[![version](https://img.shields.io/github/v/tag/AndrewMathas/aTableau?color=success&label=aTableau)](https://github.com/AndrewMathas/aTableau/releases/)
[![CTAN](https://img.shields.io/ctan/v/atableau?color=blue)](https://ctan.org/pkg/atableau)
[![LPPL](https://img.shields.io/github/license/note286/xduts?style=flat-square)](https://www.latex-project.org/lppl/)
![GitHub Release Date](https://img.shields.io/github/release-date/AndrewMathas/atableau?label=released&color=red)

# aTableau - ToDo list

## Features to be implemented

- Add a `flagged` key to make the tableaux labels into flags
- Make `empty=EMPTY` produce the top and left sides of a tableau box in the (1,1)-position
- Allow `separator` to accept a |-separated list of separators
- Add `separator style`, which accepts a |-separated lists of styles, to set the styles of the separators (for example, this would allow double and dotted lines to be used)
- Allow style settings for Multitableaux and Multidiagrams to be `|`-separated lists that are applied to the component diagrams

## Known bugs

- `\Diagram{0}` and `\Multidiagram{0|2|2}` produce incorrect results because
  the zeros are not handled correctly
- There is too much space around the empty diagrams in
  `\Multidiagram{|2,1|1||1|1}`

## Documentation

- Check Cartan conventions for residues

### Things we might do at some point

- Add anchor names for the corners of the pictures
- Allow commands defined with `\NewATableauCommand` to accept parameters
- Allow partitions to be specified by beta numbers in `\Diagram` and friends
- Allow custom styling for the different sides of the tableau/diagram borders
- Make compatible with the tagging project: see `tagpdf`

Updated: October 2026
