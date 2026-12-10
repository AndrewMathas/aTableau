#!/usr/bin/env -S uv run --script

# ---------------------------------------------------------------------------
# test_atableau.py - Andrew Mathas (C) 2022-2026
#
# Requires:
#  - uv -- this runs the script and installs the python dependencies
#  - ImageMagick is used to create image diffs of changed files
# ---------------------------------------------------------------------------

# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "numpy",
#     "pdf2image",
#     "pikepdf",
#     "pillow",
# ]
# ///


r"""
usage: test_atableau.py [-hh] [-d] [-k] [-q] [-v] [-I | -T] [-t THRESHOLD] [-w WORKERS]
                        [-e | -i | -u | -l] [files ...]

positional arguments:
  files                     Example files to test, with wild cards applied (default: all files)

options:
  -e, --extract             Extract the examples from the aTableau manual
  -i, --initialise          Initialise all of the good webp files for future comparisons
  -u, --update              Update the good files as they are checked
  -l, --lastdiff            Open image-diffs for the examples that failed on the last checking run
  -d, --diff                Open image-diffs for the examples that have changed (requires magick)
  -k, --keep                Keep the generated example image files
  -q, --quiet               Quiet mode: only print files with discrepancies
  -I, --images              Only test the example images
  -T, --tagging             Only test the PDF tagging of the files in tests/tagging
  -B, --beamer              Only test the beamer wrapper using tests/beamer/atableau_beamer.tex
  -v, --verbose             Enable verbose printing
  -t, --threshold THRESHOLD Percentage of pixels that must differ (default: 0.05)
  -w, --workers WORKERS     Number of workers to use when checking examples (default: 16)
  -h, -hh                   Help (use -hh for extended help)
"""

HELP = r"""
This python script is part of the aTableau LaTeX package. It can be used to
check that the output from the aTableau example files have not changed during
development. The example files are extracted from the aTableau manual,
atableau.tex, which is assumed to either be in the same directory as this
script, or in the parent directory. If it does not already exist, the script
creates a symbolic link that is the python equivalent of

    ln -s ../atableau.tex atableau-examples.tex

Running pdflatex on the file atableau-examples.tex extracts all of the examples
from the manual, creating a separate file in the current directory for each
example.  Running this script on the example files compares their output with
the expected output.

BEFORE starting development, the examples files should be initialised using

    test_examples.py -i

This will extract the examples from the manual, and then create a "good" webp
file for each example, such as ribbon-good.webp, for the example ribbon.tex.
The "good" webp files are then used as proxies for the expected output for the
examples.

Once the good files have been initialised, the command

    test_examples.py [files]

compiles and tests all of the matching files to check for changes. The optional
argument  <files> is interpreted liberally with wild-card expansions on both sides.
For example,

    test_examples.py tableau

tests all of the example files with names that contain 'tableau'. Use

    test_examples.py -d tableau

to display image diffs of each discrepancy with a good file.

Every plain checking run records the examples that failed in
tests/.test_failures. Running

    test_examples.py -l

re-checks just those examples and opens an image-diff for any that are
still bad, without having to remember which files failed or re-type them.
Each image-diff shows the new image, the changes in red and the good image,
which is labelled "good".

When new examples are added to the manual, they can be extracted using:

    test_examples.py -e

When they do not already exist, this will also create good webp images files
for the examples, but it will not overwrite any existing good webp files. In
fact, the `-e` option rewrites all of the example LaTeX files, without
changing the good image files. The examples should be regularly extracted
from manual as they can change, or new examples are added.

If any of the examples in the manual change in a good way, in the sense that
the example is corrected, or improved, then the good images can be updated
using:

    test_examples -u [files]

There are over 200 examples in the manual, but this script is reasonably quick
in checking all of the example files because they are processed in parallel.

PDF tagging, which makes PDF files accessible, is not visible, so it cannot
be tested by comparing images. Instead, the LaTeX files in the tests/tagging
directory, which use \DocumentMetadata{tagging=on}, are compiled with
lualatex and their structure tree, including the alternative and actual text
of each structure element, is compared with the corresponding "good" file,
such as taggingKeys-good.struct.

The beamer wrapper for the aTableau commands is only used when beamer is
loaded, so it is not tested by the examples. Instead, -B compiles
atableau_beamer.tex in the tests/beamer directory and compares an image of
all of its slides, one above the other, with the good image
atableau_beamer-good.webp. The beamer PDF is included in the distribution, so
when this test passes the PDF is restored using git checkout.

By default, the script tests the example images and the PDF tagging. Use -I
to test only the images, -T to test only the tagging and -B to test only the
beamer wrapper. All of the other options work with -I, -T and -B, so

    test_examples.py -T -i     initialises the good structure files
    test_examples.py -T -d     prints a diff for each changed structure file
    test_examples.py -T -u     updates the good structure files
    test_examples.py -I -l     re-checks the images that failed last time

The tests/tagging directory contains two kinds of files. The files whose
names start with "tagging" are written by hand. The files whose names start
with "tagged" are extracted from the taggedexample environments in the
manual, which display the good structure files beside the LaTeX code. When
-e extracts the examples from the manual it also extracts these files and
creates good structure files for any new ones. As the manual displays the
good structure files, recompile the manual after updating them.

The structure trees depend on the LaTeX kernel, so the good structure files
may need to be updated after TeX Live updates.

Andrew Mathas 2025-26
"""

# ------------------------------------------------------------------------
import argparse
import copy
import difflib
import os
import platform
import signal
import subprocess
import sys
import tempfile

# for running in parallel
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy
import pikepdf

# image conversion and comparison
from pdf2image import convert_from_path
from PIL import Image, ImageChops

# ------------------------------------------------------------------------
# execution

# A font for labelling the good image in image-diffs. ImageMagick does not
# always have a usable default font, so we look for one. If none is found,
# the label is omitted.
LABEL_FONTS = [
    "/System/Library/Fonts/Helvetica.ttc",  # macOS
    "/System/Library/Fonts/Supplemental/Arial.ttf",  # macOS
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",  # Debian/Ubuntu
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",  # Fedora
    "/usr/share/fonts/TTF/DejaVuSans.ttf",  # Arch
    "C:/Windows/Fonts/arial.ttf",  # Windows
]
LABEL_FONT = next((font for font in LABEL_FONTS if os.path.isfile(font)), None)

# Label the good image, which is the last of the three images, by adding
# a strip above every image and writing "good" in the strip above the good
# image, so the label never covers the image and the images stay aligned.
GOOD_LABEL = (
    rf"""-gravity north -splice 0x40 \
  \( -clone 2 -font "{LABEL_FONT}" -pointsize 30 -fill blue -annotate +0+6 good \) \
  -delete 2 +gravity"""
    if LABEL_FONT
    else ""
)

# An image magick command to open up an example image and its good
# version, with an image-diff in the middle.
COMPARE_IMAGES = r"""magick {image}.webp {image}-good.webp \
  \( -clone 0 -fuzz 10% -trim +repage -bordercolor white -border 20 \) \
  \( -clone 1 -fuzz 10% -trim +repage -bordercolor white -border 20 \) \
  \( -clone 2 -clone 3 -compose difference -composite -threshold 5% \
     -fill red -opaque white -transparent black \) \
  \( -clone 3 -clone 4 -compose over -composite \) \
  -delete 0,1,4 \
  -swap 1,2 \
  -background white GOOD_LABEL \
  -bordercolor white -border 10 \
  -bordercolor blue -border 5 \
  +smush +10 {image_diff}
""".replace("GOOD_LABEL", GOOD_LABEL)

# Per-pixel colour difference (0-255) at or below which a change is treated as
# rendering/encoding noise rather than a genuine change to the example.
PIXEL_TOLERANCE = 8

# Where the file stems that failed the last plain checking run are recorded,
# for -l/--lastdiff to re-check and diff without retyping them.
LAST_FAILURES_FILE = ".test_failures"

# The beamer test compiles the beamer example, which uses the beamer wrapper
# for the aTableau commands, in the tests/beamer directory. Its good image
# shows all of the slides, one above the other.
BEAMER_FILE = "atableau_beamer"

# The LaTeX files extracted from the manual contain this comment, which
# distinguishes the tagged examples from the hand-written tagging tests
EXTRACTED_MARKER = "% Extracted from the aTableau manual"


def run_command(cmd):
    r"""
    Short-cut for shell commands. On failure the raised CalledProcessError
    carries the captured output (as text) so the caller can surface the error.
    """
    subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)


def _ignore_sigint():
    """
    Worker initialiser: ignore Ctrl-C in the workers so that a SIGINT interrupts
    only the main process, which then shuts the pool down (see below). Without
    this the workers each raise their own KeyboardInterrupt and spew tracebacks.
    """
    signal.signal(signal.SIGINT, signal.SIG_IGN)


def run_parallel_command(options, files):
    """
    Run parallel commands corresponding to options.action on the list of
    example files.
    """
    command = (TAGGING_ACTIONS if options.tagging else ACTIONS)[options.action]
    bad_examples = []
    failed_files = []  # raw file stems, for -l/--lastdiff (see save_last_failures)
    # Not using a `with` block: on Ctrl-C its __exit__ would call shutdown(wait=True)
    # and block until every queued task finished -- making Ctrl-C look ignored.
    executor = ProcessPoolExecutor(
        max_workers=options.workers, initializer=_ignore_sigint
    )
    try:
        futures = {executor.submit(command, file, options): file for file in files}
        passed = 0
        for future in as_completed(futures):
            file = futures[future]
            try:
                result = future.result()  # Raises exception if command() fails
                if result:
                    bad_examples.append(result)
                    failed_files.append(file)
                else:
                    passed += 1

            except Exception as error:
                message = f"Error running {options.action} on {file}: {error}"
                # surface the tail of any captured output (e.g. the LaTeX error)
                output = getattr(error, "stdout", "") or getattr(error, "output", "")
                if output:
                    message += "\n" + "\n".join(str(output).splitlines()[-15:])
                print(red_text(message))
                bad_examples.append(message)
                failed_files.append(file)

    except KeyboardInterrupt:
        print(red_text("\nInterrupted -- stopping."), flush=True)
        # terminate the workers (they ignore SIGINT) so shutdown returns at once
        # instead of waiting for the queued examples to finish compiling
        for process in getattr(executor, "_processes", {}).values():
            process.terminate()
        executor.shutdown(wait=True)
        sys.exit(130)

    executor.shutdown(wait=True)

    if options.action == "checking":
        save_last_failures(failed_files)

    if bad_examples:
        if options.action == "updating":
            for file in bad_examples:
                # ask for confirmation before updating good image files
                # we can't do this from inside a parallel worker
                if "Error" in file:
                    print(file)
                else:
                    ext = ".struct" if options.tagging else ".webp"
                    response = input(f"Update good file for {file}? [N/y] ")
                    if response.strip().lower() in ["y", "yes"]:
                        os.replace(f"{file}{ext}", f"{file}-good{ext}")
                        print(f" - {example_number(file):<14} updated ({file})")


    if not options.quiet:
        if options.action == "updating":
            # the examples that changed were updated, or not, above. Report
            # the numbers of changed and unchanged examples, omitting zeros
            changed = sum("Error" not in file for file in bad_examples)
            counts = [
                f"{number} {kind}"
                for number, kind in ((changed, "changed"), (passed, "unchanged"))
                if number > 0
            ]
            if counts:
                example = "example" if changed + passed == 1 else "examples"
                print(f"\n{example.capitalize()}: {', '.join(counts)}")
        else:
            # report the numbers of passed and failed examples, omitting zeros
            failed = len(bad_examples)
            verb = options.action.replace("ing", "ed")
            if failed == 0:
                example = "example" if passed == 1 else "examples"
                print(f"\n{passed} {example} {verb}")
            else:
                example = "example" if passed + failed == 1 else "examples"
                counts = ", ".join(
                    f"{number} {kind}"
                    for number, kind in ((passed, "passed"), (failed, "failed"))
                    if number > 0
                )
                print(f"\n{passed + failed} {example} {verb}: {counts}")

    return bad_examples


def save_last_failures(failed_files):
    r"""
    Record the file stems that just failed a checking run in
    LAST_FAILURES_FILE, for -l/--lastdiff to pick up later. Always
    overwrites: an empty list clears a previous run's stale failures.
    """
    with open(LAST_FAILURES_FILE, "w") as failures:
        failures.write("\n".join(sorted(failed_files)))
        if failed_files:
            failures.write("\n")


def load_last_failures():
    r"""
    Return the file stems recorded by the last checking run, or an empty
    list if LAST_FAILURES_FILE does not exist yet.
    """
    if not os.path.isfile(LAST_FAILURES_FILE):
        return []
    with open(LAST_FAILURES_FILE, "r") as failures:
        return [line.strip() for line in failures if line.strip()]


def open_file(file):
    r"""
    Open an (image) file. Exactly how this is done is platform dependent.
    """
    match platform.system():
        case "Darwin":
            subprocess.run(["open", str(file)])
        case "Linux":
            subprocess.run(["xdg-open", str(file)])
        case "Windows":
            os.startfile(str(file))


# ------------------------------------------------------------------------
# utility functions


def red_text(text):
    """
    Return a string that makes `text` red  when printed to the terminal
    """
    return f"\033[31m{text}\033[39m"


def example_number(file):
    """
    Look in the example file `file`.tex to find the example number, which is on
    a line of the form "% Example N, page M".
    """
    with open(f"{file}.tex", "r") as example:
        for line in example:
            if line.startswith("% Example"):
                return line[1:].strip()

    if file == BEAMER_FILE:
        return "Beamer, slides"

    raise ValueError(red_text(f" - no '% Example ...' line found in {file}.tex"))


def make_image(file, ext):
    """
    Make a webp image for the example `file` with the specified
    "extension", which is either '-good.webp' or '.webp'
    """
    if not os.path.isfile(f"{file}.tex"):
        raise FileNotFoundError(red_text(f" - {file} not found!"))

    # make the LaTeX file halt on error, otherwise run_parallel_command will hang
    run_command(f"pdflatex -halt-on-error -interaction=nonstopmode {file}")

    # make the webp image file. The examples have one page, but the beamer
    # example has several slides, which are stacked vertically in one image
    pages = convert_from_path(
        f"{file}.pdf", last_page=None if file == BEAMER_FILE else 1
    )
    image = Image.new(
        "RGB",
        (max(page.width for page in pages), sum(page.height for page in pages)),
        "white",
    )
    top = 0
    for page in pages:
        image.paste(page, (0, top))
        top += page.height
    image.save(f"{file}{ext}", "WEBP")

    # remove the PDF and the auxiliary files, except that the beamer PDF is
    # kept because it is included in the distribution
    keep = (".tex", ".webp", ".pdf") if file == BEAMER_FILE else (".tex", ".webp")
    for aux in Path().glob(f"{file}.*"):
        if aux.suffix not in keep:
            aux.unlink()


def different_images(file, options):
    """
    Return `True` or `False` depending on whether the image has changed.

    Two images differ if their dimensions differ, or if more than
    `options.threshold` percent of their pixels differ by more than
    PIXEL_TOLERANCE.  Counting the fraction of meaningfully-changed pixels is
    both scale-independent and sensitive to small, localised changes, whereas
    the mean difference over the whole image is neither.
    """
    image = Image.open(f"{file}.webp")
    good = Image.open(f"{file}-good.webp")

    # A change in size is always a change. (Otherwise ImageChops.difference
    # silently compares only the overlapping region and can miss the change.)
    if image.size != good.size:
        if options.verbose:
            print(f"{file=}: size changed {good.size} -> {image.size}")
        return True

    # per-pixel change magnitude (max across colour channels), then the
    # percentage of pixels that changed by more than the tolerance
    diff = numpy.asarray(ImageChops.difference(image, good))
    per_pixel = diff.max(axis=-1) if diff.ndim == 3 else diff
    changed = 100.0 * numpy.count_nonzero(per_pixel > PIXEL_TOLERANCE) / per_pixel.size

    if options.verbose:
        print(f"{file=}: {changed=:.3f}%")
    return changed > options.threshold


def find_example_files(files):
    """
    Determine the files to look at -- we glob for maximum effect
    """
    example_files = []
    for file in files:
        pattern = file if "." in file else f"*{file}*.tex"
        example_files.extend(Path(f).stem for f in Path().glob(pattern))

    # remove the files that we don't want to test
    for bad in ["", "atableau-examples"]:
        try:
            example_files.remove(bad)
        except ValueError:
            pass

    return example_files


# ------------------------------------------------------------------------
# action -> ACTION[action] = {action}_image()


def initialising_image(file, options):
    """
    Recompile the LaTeX example and convert the PDF file to a webp file
    to a "good" webp image, with name `file`-good.webp
    """
    make_image(file, "-good.webp")
    if not options.quiet:
        print(f" - {example_number(file):<14} image created ({file}-good.webp)")


def extracting_image(file, options):
    """
    After updating the example LaTeX files, make good image files for
    any new examples.
    """
    if not os.path.isfile(f"{file}-good.webp"):
        initialising_image(file, options)


def updating_image(file, options):
    """
    Update the good webp image for file
    """
    make_image(file, ".webp")
    if different_images(file, options):
        if options.diff:
            # create a side-by-side image and then open it, so that it is
            # visible when we are asked whether to update the good image
            image_diff = Path(tempfile.gettempdir()) / f"{file}.png"
            run_command(COMPARE_IMAGES.format(image=file, image_diff=image_diff))
            open_file(image_diff)
        return file

    else:
        if not options.quiet:
            print(
                f" - {example_number(file):<14} has not changed ({file}): NOT updated"
            )
        if not options.keep:
            os.remove(f"{file}.webp")


def checking_image(file, options):
    """
    Check to see whether the webp file is good
    """
    make_image(file, ".webp")
    example, page = example_number(file).split(", ")
    if different_images(file, options):
        bad_example = f" - {example:<13}: BAD {page:<7} ({file})"
        if not options.quiet:
            print(red_text(bad_example))
        if options.diff:
            # create a side-by-side image and then open it
            image_diff = Path(tempfile.gettempdir()) / f"{file}.png"
            run_command(COMPARE_IMAGES.format(image=file, image_diff=image_diff))
            open_file(image_diff)

        return bad_example

    elif not options.quiet:
        print(f" - {example:<13}: OK  {page:<7} ({file})")

    if not options.keep:
        os.remove(f"{file}.webp")


# ------------------------------------------------------------------------
# PDF tagging tests


# structure elements that LaTeX always adds, which are omitted from the
# structure trees
OMITTED_STRUCTURE = ("/Document", "/text-unit", "/text")


def structure_tree(pdf_file):
    r"""
    Return a string describing the structure tree of `pdf_file`. Each
    structure element is printed on a separate line, indented by its depth in
    the tree, together with its alternative and actual text, when present.
    Marked content, which links the structure to the page contents, is not
    included because it is not stable between compilations. The Document,
    text-unit and text elements, which LaTeX adds for the document and its
    paragraphs, are omitted because they are always present.
    """
    lines = []

    def walk(node, depth):
        if isinstance(node, pikepdf.Array):
            for kid in node:
                walk(kid, depth)
            return
        if not isinstance(node, pikepdf.Dictionary) or "/S" not in node:
            return  # marked content
        if str(node.S) in OMITTED_STRUCTURE:
            if "/K" in node:
                walk(node.K, depth)
            return
        line = "  " * depth + str(node.S)[1:]
        for key in ("/Alt", "/ActualText"):
            if key in node:
                value = str(node[key]).replace("\n", " ")
                line += f" {key[1:]}={value!r}"
        lines.append(line)
        if "/K" in node:
            walk(node.K, depth + 1)

    with pikepdf.open(pdf_file) as pdf:
        root = pdf.Root.get("/StructTreeRoot")
        if root is None:
            return "No structure tree\n"
        walk(root.get("/K"), 0)

    return "\n".join(lines) + "\n"


def make_struct(file, ext):
    """
    Compile the tagging test `file` with lualatex and write its structure tree
    to a file with "extension" ext, which is either '-good.struct' or '.struct'.
    The file is compiled twice because tagging uses cross-references.
    """
    if not os.path.isfile(f"{file}.tex"):
        raise FileNotFoundError(red_text(f" - {file} not found!"))

    for _ in range(2):
        run_command(f"lualatex -halt-on-error -interaction=nonstopmode {file}")

    with open(f"{file}{ext}", "w") as struct:
        struct.write(structure_tree(f"{file}.pdf"))

    for aux in Path().glob(f"{file}.*"):
        if aux.suffix not in (".tex", ".struct"):
            aux.unlink()


def struct_diff(file):
    """
    Return a unified diff of the good and new structure trees for `file`
    """
    with open(f"{file}-good.struct") as good, open(f"{file}.struct") as new:
        return "".join(
            difflib.unified_diff(
                good.readlines(),
                new.readlines(),
                fromfile=f"{file}-good.struct",
                tofile=f"{file}.struct",
            )
        )


def initialising_struct(file, options):
    """
    Create the good structure file for the tagging test `file`
    """
    make_struct(file, "-good.struct")
    if not options.quiet:
        print(f" - {example_number(file):<14} structure created ({file}-good.struct)")


def updating_struct(file, options):
    """
    Create a new structure file for `file`, which is returned when it differs
    from the good structure file so that it can be updated.
    """
    make_struct(file, ".struct")
    diff = struct_diff(file)
    if diff:
        if options.diff:
            print(diff)
        return file

    if not options.quiet:
        print(f" - {example_number(file):<14} has not changed ({file}): NOT updated")
    if not options.keep:
        os.remove(f"{file}.struct")


def checking_struct(file, options):
    """
    Check whether the structure tree for `file` agrees with the good structure tree
    """
    make_struct(file, ".struct")
    example, kind = example_number(file).split(", ")
    diff = struct_diff(file)
    if diff:
        bad_example = f" - {example:<13}: BAD {kind:<7} ({file})"
        if not options.quiet:
            print(red_text(bad_example))
        if options.diff or options.verbose:
            print(diff)
        return bad_example

    elif not options.quiet:
        print(f" - {example:<13}: OK  {kind:<7} ({file})")

    if not options.keep:
        os.remove(f"{file}.struct")


def extracting_struct(file, options):
    """
    Make good structure files for any new tagging tests.
    """
    if not os.path.isfile(f"{file}-good.struct"):
        initialising_struct(file, options)


# possible action commands for the tagging tests
TAGGING_ACTIONS = {
    "checking": checking_struct,
    "initialising": initialising_struct,
    "extracting": extracting_struct,
    "updating": updating_struct,
}

# possible action commands
ACTIONS = {
    "checking": checking_image,
    "initialising": initialising_image,
    "extracting": extracting_image,
    "updating": updating_image,
}

# ------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="test aTableau example files for changes",
        add_help=False,  # will override default help
    )

    parser.add_argument(
        "files",
        nargs="*",
        default=[""],
        help="Example files to test, with wild cards applied (default: all files)",
    )

    action = parser.add_mutually_exclusive_group()
    action.set_defaults(action="checking")
    action.add_argument(
        "-e",
        "--extract",
        action="store_const",
        const="extracting",
        dest="action",
        help="Extract the examples from the aTableau manual",
    )
    action.add_argument(
        "-i",
        "--initialise",
        action="store_const",
        const="initialising",
        dest="action",
        help="Initialise all of the good webp files for future comparisons",
    )
    action.add_argument(
        "-u",
        "--update",
        action="store_const",
        const="updating",
        dest="action",
        help="Update the good files as they are checked",
    )
    action.add_argument(
        "-l",
        "--lastdiff",
        action="store_const",
        const="lastdiff",
        dest="action",
        help="Open image-diffs for the examples that failed on the last checking run",
    )

    parser.add_argument(
        "-d",
        "--diff",
        action="store_true",
        default=False,
        help="open image-diffs for the examples that have changed",
    )

    parser.add_argument(
        "-k",
        "--keep",
        action="store_true",
        default=False,
        help="Keep example image files (default: False)",
    )

    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        default=False,
        help="Quiet mode: only print files with discrepancies (default: False)",
    )

    suite = parser.add_mutually_exclusive_group()
    suite.add_argument(
        "-I",
        "--images",
        action="store_true",
        default=False,
        help="Only test the example images (default: test images and tagging)",
    )
    suite.add_argument(
        "-T",
        "--tagging",
        action="store_true",
        default=False,
        help="Only test the PDF tagging of the files in tests/tagging"
        " (default: test images and tagging)",
    )
    suite.add_argument(
        "-B",
        "--beamer",
        action="store_true",
        default=False,
        help="Only test the beamer wrapper using tests/beamer/atableau_beamer.tex"
        " (default: not tested)",
    )

    parser.add_argument(
        "-t",
        "--threshold",
        action="store",
        type=float,
        default=0.05,
        help="Percentage of pixels that must differ for a change (default: 0.05)",
    )

    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        default=False,
        help="Enables verbose printing",
    )

    parser.add_argument(
        "-w",
        "--workers",
        action="store",
        type=int,
        default=16,
        help="Number of workers/threads to use when checking examples (default: 16)",
    )

    parser.add_argument("-h", "--help", action="count", default=0)

    options = parser.parse_args()

    # work in the tests directory, which contains this script
    tests_dir = Path(__file__).resolve().parent
    os.chdir(tests_dir)

    # Test the atableau.sty in this repository, rather than an installed
    # copy, by putting the repository in TEXINPUTS after the current
    # directory, so that the file being compiled is always the one in the
    # current directory. The user's TEXINPUTS is kept, and the trailing
    # separator adds the default paths.
    repository = tests_dir.parent
    os.environ["TEXINPUTS"] = (
        f".{os.pathsep}{repository}{os.pathsep}"
        f"{os.environ.get('TEXINPUTS', '')}{os.pathsep}"
    )

    # help those who ask for help
    if options.help > 0:
        parser.print_help()
        if options.help == 1:
            sys.stdout.write("\nFor extended help use -hh\n")
        else:
            sys.stdout.write(HELP)
        sys.exit()

    if not os.path.isfile("atableau-examples.tex"):
        print("Adding a symlink to atableau-examples.tex")
        if os.path.isfile("../atableau.tex"):
            os.symlink("../atableau.tex", "atableau-examples.tex")
        else:
            raise FileNotFoundError(
                red_text(" - unable to find atableau.tex and atableau-examples.tex")
            )

        # next extract the example files
        options.action = "extracting"

    if options.action == "extracting":
        print("Extracting example files from the aTableau manual")

        # remove all of the old example files in case some names have changed
        for f in Path().glob("*.tex"):
            if f.stem != "atableau-examples":
                f.unlink(missing_ok=True)

        # and the old tagged examples, but not the hand-written tagging tests
        for f in Path("tagging").glob("*.tex"):
            if EXTRACTED_MARKER in f.read_text():
                f.unlink()

        # extract the examples from the manual (and clean up latex files)
        run_command(
            "pdflatex -halt-on-error -interaction=nonstopmode atableau-examples"
            " && latexmk -C atableau-examples"
        )

    # The image tests are in the tests directory, the beamer test is in
    # tests/beamer, and the tagging tests are in tests/tagging. By default
    # the image and tagging tests are run: -I selects the image tests, -T the
    # tagging tests and -B the beamer test.
    # The tagging tests have their own directory because extracting the
    # examples from the manual removes the LaTeX files in tests.
    suites = []
    if options.beamer:
        suites.append(("beamer wrapper", tests_dir / "beamer", False))
    else:
        if not options.tagging:
            suites.append(("example images", tests_dir, False))
        if not options.images:
            suites.append(("PDF tagging", tests_dir / "tagging", True))

    all_bad_examples = []  # the failures from all suites, reported at the end
    for title, directory, tagging in suites:
        # each suite gets its own copy of the options because -l changes them
        suite_options = copy.copy(options)
        suite_options.tagging = tagging
        os.chdir(directory)
        heading = f"\nTesting {title} in {directory.relative_to(tests_dir.parent)}"

        if suite_options.action == "lastdiff" or (
            suite_options.action == "updating" and options.files == [""]
        ):
            # re-check exactly the files that failed last time (no wildcard
            # matching: these are already-resolved file stems) and open a
            # diff for any that are still bad, or (for a filename-less -u)
            # update just those rather than every example
            example_files = load_last_failures()
            if not example_files:
                print(heading)
                print(
                    f"No {title} failures recorded in {LAST_FAILURES_FILE}"
                    " -- run test_atableau.py first"
                )
                continue
            if suite_options.action == "lastdiff":
                suite_options.action = "checking"
                suite_options.diff = True
        else:
            # populate the list of examples that we need to look at
            example_files = find_example_files(options.files)
            if not example_files and options.files != [""]:
                continue  # no matching files in this suite

        if len(suites) > 1 and not options.quiet:
            print(heading)

        # act on the example files. When extracting, this creates the good
        # files for any new examples, including the good structure files for
        # the tagged examples that are displayed in the manual
        bad_examples = run_parallel_command(suite_options, example_files)
        if suite_options.action == "checking":
            # errors are printed in full when they happen, so only their
            # first line is listed at the end
            all_bad_examples += [bad.splitlines()[0] for bad in sorted(bad_examples)]

        # the beamer PDF is in the distribution, so restore it when it passes
        if (
            options.beamer
            and suite_options.action == "checking"
            and not bad_examples
        ):
            subprocess.run(
                ["git", "checkout", "--", f"{BEAMER_FILE}.pdf"],
                capture_output=True,
            )

    # list the failures once all of the suites have finished
    if all_bad_examples:
        print(red_text("\nBAD examples:\n" + "\n".join(all_bad_examples)))
