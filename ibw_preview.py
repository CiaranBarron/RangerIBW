#!/usr/bin/env python3
"""
Class to hold IBW images for analysis, uses the igor.binarywave object. 

Ciaran Barron 2025
"""
import sys
import pathlib
import igor.binarywave as igor
import matplotlib.pyplot as plt

class IBW:
    '''Class to load and store IBW file and convert to np arrays'''

    def __init__(self, filepath):
        '''Store file details, ibw file, image channels, image notes, etc'''

        self._filepath = filepath
        self._filename = pathlib.PurePath(filepath).parts[-1]

        self._ibw = igor.load(filepath)
        self._channel_keys = [ n.decode() for n in self._ibw['wave']['labels'][2][1:]]

        self.timestamp = self._ibw['wave']['wave_header']['creationDate']
        self.images = {}
        self.notes = {}

        self.load_images()
        self.load_notes()

    def load_images(self):
        '''create a dict of the images stored as arrays'''
        for i, channel_name in enumerate(self._channel_keys):
            image = self._ibw['wave']['wData'][:,:,i]
            self.images[channel_name] = image

    def load_notes(self):
        '''load image notes, if there is a note which contatins a float convert, else save as str'''
        notes = self._ibw['wave']['note'].decode("utf-8", errors='ignore')

        for note in notes.split("\r"):
            nsplit = note.split(":")

            # single length notes - skip - no content
            if len(nsplit) < 2:
                continue

            # two length note - convert if float. else leave as str. 
            elif len(nsplit) == 2:
                note_name = nsplit[0]
                note_content = nsplit[1]
                try:
                    self.notes[note_name] = float(note_content)
                except (ValueError, TypeError):
                    self.notes[note_name] = note_content

            # mult-length notes - when split on ":"
            else:
                note_name = nsplit[0]
                note_content = ":".join(nsplit[1:])
                self.notes[note_name] = note_content


if __name__ == "__main__": 
    # Ranger passes input file path and expected output preview path via arguments
    if len(sys.argv) < 3:
        print("Usage: ibw_preview.py <input_ibw> <output_cache_path>")
        sys.exit(1)

    input_file = sys.argv[1]
    output_cache_path = sys.argv[2]

    # Ignore Force curve ibw saves (checks file name specifically)
    if "Force" in pathlib.Path(input_file).name:
        print(f"Force curve IBW file detected, skipping preview generation: {input_file}", file=sys.stderr)
        sys.exit(1)

    try:
        test = IBW(input_file)
        channels = test._channel_keys
        
        if not channels:
            sys.exit(1)

        channel_name = channels[0]
        image_data = test.images[channel_name]

        # -----------------------------------------------------------------
        # Build Header Text (Title + Select Notes)
        # -----------------------------------------------------------------
        title_str = f"Channel: {channel_name}"
        
        # Pick key AFM metadata fields if available (fallbacks to showing a few notes)
        key_fields = ['ScanSize', 'ScanRate', 'SetPoint', 'IntegralGain', 'ImageNote']
        selected_notes = [f"{k}: {test.notes[k]}" for k in key_fields if k in test.notes]

        if selected_notes:
            header_text = f"{title_str}\n" + "\n".join(selected_notes)
        else:
            # If standard AFM keys aren't found, grab the first 2 available notes
            first_few = [f"{k}: {v}" for k, v in list(test.notes.items())[:2]]
            header_text = f"{title_str}\n" + "\n".join(first_few) if first_few else title_str

        # -----------------------------------------------------------------
        # Render Figure with Header & Save
        # -----------------------------------------------------------------
        fig, ax = plt.subplots(figsize=(5, 5.5), dpi=120)
        
        # Display array (transposed .T keeps Igor scan orientation upright)
        ax.imshow(image_data.T, cmap='gray')
        ax.axis('off') # Hide tick marks/axes for clean look

        # Add the title/notes formatted above the frame
        ax.set_title(header_text, fontsize=9, fontweight='bold', loc='left', multialignment='left', wrap=True, pad=10)

        plt.tight_layout()
        plt.savefig(output_cache_path, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        sys.exit(0)

    except Exception as e:
        print(f"Failed to render preview: {e}", file=sys.stderr)
        sys.exit(1)