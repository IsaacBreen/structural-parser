from __future__ import annotations

import pathlib
import re


def refractor_name(name: str) -> str:
    return name.strip().lower().replace(" ", "_").replace("&", "and")


def split_file(file_path: str, output_dir: str = "split"):
    # Regular expression pattern for a main heading
    main_heading_pattern = re.compile(r"^# ([^\n]+)\n# =+\n", re.MULTILINE)
    # Regular expression pattern for a subheading
    subheading_pattern = re.compile(r"^# ([^\n]+)\n# -+\n", re.MULTILINE)

    # Open the file
    with open(file_path, "r") as file:
        # Read the entire file into a string
        file_contents = file.read()

    # Split the file into sections at the main headings
    sections = main_heading_pattern.split(file_contents)[1:]

    # Iterate over the sections
    for i in range(0, len(sections), 2):
        # Convert the main heading into snake_case
        main_heading = refractor_name(sections[i])
        section_contents = sections[i + 1]

        # Create a directory for the main heading
        pathlib.Path(output_dir, main_heading).mkdir(parents=True, exist_ok=True)

        # Split the section contents into subheadings
        subheadings = subheading_pattern.split(section_contents)

        # Prepend the main heading to the subheadings
        subheadings.insert(0, main_heading)

        # Iterate over the subheadings
        for j in range(0, len(subheadings), 2):
            subheading = refractor_name(subheadings[j])
            subheading_contents = subheadings[j + 1].strip()

            # If the file is blank, skip it
            if subheading_contents == "":
                continue

            # Comment anything that isn't already commented
            subheading_contents = re.sub(
                r"^(?!#)", "# ", subheading_contents, flags=re.MULTILINE
            )

            # Create a file for the subheading
            subheading_file_path = pathlib.Path(
                output_dir, main_heading, subheading + ".py"
            )
            with open(subheading_file_path, "w") as subheading_file:
                subheading_file.write(subheading_contents)


if __name__ == "__main__":
    split_file("python.gram")
