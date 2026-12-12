"""Step 8.11: the extra prompts for CLIP's name (prompts8.py chooses the wording on DEV crops; v29_s8q uses them)."""
PERSON = ['a person', 'a railway worker in a high-visibility vest', 'people standing on a railway track', 'a person lying on a railway track', 'a child']
INFRA = ['a railway switch motor', 'a point machine beside the rails', 'a switch motor cover between the rails', 'railway switch points', 'a railway frog', 'a check rail', 'a balise between the rails', 'a rail joint',
         'a railway sleeper', 'an axle counter', 'a cable duct beside the track']
WORD = {'A': lambda x: f'a photo of {x}', 'B': lambda x: f'{x} on a railway track, seen from a train'}
PERSON_AB = [f(x) for f in WORD.values() for x in PERSON]      # person: both wordings (ensemble)
INFRA_B = [WORD['B'](x) for x in INFRA]                        # infrastructure: wording B (A almost never answers)
