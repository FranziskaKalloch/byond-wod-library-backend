CATEGORIES = ['Skill', 'Strength', 'Power', 'Power Endurance', 'Muscular Endurance', 'Metabolic Conditioning', 'Endurance', 'Functional Bodybuilding']
GYM_TOPICS = ['Toes-to-Bar','Bar Muscle-up','Ring Muscle-up','Handstand Push-ups','Strict Handstand Push-ups','Handstand Hold','Handstand Walk','Wall Walk','Rope Climb','Pull-up','Dip','Rings']
BARBELL_TOPICS = ['Snatch','Clean','Jerk','Front Squat','Back Squat','Overhead Squat','Deadlift','Thruster','Strict Press','Push Press','Power Clean','Power Snatch','Hang Power Clean','Hang Power Snatch','Push Jerk','Split Jerk','Hang Clean','Hang Snatch']
TRAINING_TYPES = ['Skill','Strength','Conditioning','Mixed']
FORMATS = ['Sets and Reps', 'For Time', 'Rounds For Time', 'Chipper', 'EMOM', 'Ladder', 'AMRAP', 'Tabata', 'Max Unbroken Reps', 'Intervals']
LEGACY_SUPPORTED_FORMATS = ['Continuous','Other','Sets / Reps']
COLLECTIONS = {'main':'Workouts','daily':'Metcon of the Week','gymnastics':'Gymnastic','barbell':'Barbell','erg':'Erg Only','bodyweight':'Bodyweight'}
ENTRY_TYPES = {'workout':'Workout','skill':'Skill','strength':'Strength'}

LEGACY_FORMATS = {'Intervalle':'Intervals','Sätze / Wiederholungen':'Sets and Reps','Kontinuierlich':'Continuous','Sonstiges':'Other'}
EQUIPMENT_ALIASES = {'Langhantel':'Barbell','Langhanteln':'Barbell','Ruderergometer':'Rower','Rudern':'Row','Kurzhantel':'Dumbbell','Kurzhanteln':'Dumbbells','Springseil':'Jump Rope','Wand':'Wall','Freie Strecke':'Open Space','Kein Equipment':'None','Ohne Equipment':'None','Eigengewicht':'Bodyweight','Rig / Klimmzugstange':'Rig / Pull-up Bar','Klimmzugstange':'Pull-up Bar','Reck':'Pull-up Bar','Ringe':'Rings','Boden':'Floor','Carry-Gewichte (Art offen)':'Carry weights (unspecified)','Frontkniebeuge':'Front Squat','Ausfallschritt':'Lunge'}
SCORE_OPTIONS = ['Total Time (lower is better)','Max Weight (higher is better)','Total Reps (higher is better)','Rounds + Reps (higher is better)','Total Distance (higher is better)']

LEGACY_CATEGORIES = {'Ausdauer': 'Endurance', 'Kraftausdauer': 'Muscular Endurance', 'Maximalkraft': 'Strength', 'Schnellkraft': 'Power', 'Technik / Skill': 'Skill', 'Hypertrophie': 'Functional Bodybuilding', 'Regeneration': 'Metabolic Conditioning', 'Movement Conditioning': 'Metabolic Conditioning', 'Gymnastic Bias': 'Metabolic Conditioning', 'Barbell Bias': 'Metabolic Conditioning', 'Weightlifting': 'Strength', 'Metcon': 'Metabolic Conditioning', 'Odd Object': 'Metabolic Conditioning', 'Workout': 'Metabolic Conditioning', 'Conditioning': 'Metabolic Conditioning', 'Muscle Endurance': 'Muscular Endurance', 'Strength Endurance': 'Muscular Endurance', 'Mixed Modal': 'Metabolic Conditioning', 'Strength under Fatigue': 'Strength'}
RETIRED_CATEGORIES = {'Workout': 'Metabolic Conditioning', 'Conditioning': 'Metabolic Conditioning', 'Muscle Endurance': 'Muscular Endurance', 'Strength Endurance': 'Muscular Endurance', 'Mixed Modal': 'Metabolic Conditioning', 'Strength under Fatigue': 'Strength'}
CATEGORY_FOCUS = {'Mixed Modal': 'Mixed Modal', 'Strength under Fatigue': 'Strength under Fatigue'}

EQUIPMENT_ALIASES.update({'Dumbell': 'Dumbbells', 'Dumbells': 'Dumbbells', 'Dumbbell': 'Dumbbells', 'Kettlebell': 'Kettlebells', 'BikeErg': 'Bike Erg', 'SkiErg': 'Ski Erg', 'Ski-Erg': 'Ski Erg', 'D-Ball': 'D-Balls', 'Sandbag': 'Sandbags', 'Fan BIke': 'Air Bike (Echo / Assault Bike)', 'Fan Bike': 'Air Bike (Echo / Assault Bike)', 'Air Bike': 'Air Bike (Echo / Assault Bike)', 'Echo Bike': 'Air Bike (Echo / Assault Bike)', 'Assault Bike': 'Air Bike (Echo / Assault Bike)', 'Rig / Pull-up Bar': 'High Bar', 'Pull-up Bar': 'High Bar'})

FOCUS_OPTIONS = ['Grip Bias', 'Bodyweight', 'Gymnastics', 'Weightlifting', 'Barbell Cycling', 'For Max Load', 'Strength', 'Skill', 'Carries', 'Midline', 'Engine', 'Accessory']
FOCUS_ALIASES = {'Dumbbell': None, 'Dumbbells': None, 'DB': None, 'Longer Workouts': None, 'Shoulder Bias': None, 'Overhead Work': None, 'Lunges': None, 'Lunge': None, 'Squat': None, 'Hinge': None, 'Muscular Endurance': None, 'Muscle Endurance': None, 'Strength Endurance': None, 'Kraftausdauer': None, 'Functional Bodybuilding': None, 'Mixed Modal Muscular Endurance': None, 'Mixed Modal Muscle Endurance': None, 'Mixed Modal Muscle Endurace': None, 'Power': None, 'Power Endurance': None, 'Mixed Modal': None, 'High Rep Workout': None, 'Jump Rope': None, 'Jump Ropes': None, 'Seilspringen': None, 'Chipper': None, 'Unterbrechungen': None, 'Intervals': None, 'Interruptions': None, 'Interruption': None, 'Intervalle': None, 'interuptions': None, 'Gymnastic': 'Gymnastics', 'Handstand': 'Gymnastics', 'Handstand Walk': 'Gymnastics', 'Handstand Hold': 'Gymnastics', 'Handstand Push-ups': 'Gymnastics', 'Strict Handstand Push-ups': 'Gymnastics', 'Grip': 'Grip Bias', 'Strength under Fatigue': 'Strength', 'Kraft unter Vorermüdung': 'Strength', 'Strength under Fatigue*': 'Strength', 'Strength Conditioning': 'Strength', 'Strength Conditioning*': 'Strength', 'Absolute Strength': 'Strength', 'Maximalkraft': 'Strength', 'MetCon': 'Engine', 'Metcon': 'Engine', 'Metcon Workout': 'Engine', 'Metabolic Conditioning': 'Engine', 'Conditioning': 'Engine', 'Endurance': 'Engine', 'Sprints': 'Engine', 'Erg': 'Engine', 'Carrys': 'Carries', 'Carry': 'Carries', 'Tragen': 'Carries', 'Accessory Bias': 'Accessory', 'Schulter': None, 'Überkopf': None}
FORMAT_FEATURES = ['Intervals', 'Interruptions']
FORMAT_FEATURE_ALIASES = {'Intervals': 'Intervals', 'Intervalle': 'Intervals', 'Interruptions': 'Interruptions', 'Interruption': 'Interruptions', 'interuptions': 'Interruptions', 'Unterbrechungen': 'Interruptions'}
GYM_TOPIC_ALIASES = {'Strict Handstand Push Up': 'Strict Handstand Push-ups', 'Strict Handstand Push-up': 'Strict Handstand Push-ups', 'Strict Handstand Push Ups': 'Strict Handstand Push-ups', 'Strict Handstand Push-Ups': 'Strict Handstand Push-ups', 'Ring Muscle Up': 'Ring Muscle-up', 'Ring Muscle-Up': 'Ring Muscle-up', 'Ring Muscle-ups': 'Ring Muscle-up', 'Handstand Holds': 'Handstand Hold'}

EQUIPMENT_GROUPS = {'Cardio': ['Rower', 'Air Bike (Echo / Assault Bike)', 'Bike Erg', 'Ski Erg', 'Assault Runner'], 'Free Weights': ['Dumbbells', 'Kettlebells', 'Barbell', 'Weight Plates'], 'Gymnastics': ['High Bar', 'Low Bar', 'Rings', 'Rope', 'GHD', 'Parallettes', 'Dip Bars'], 'Odd Objects': ['Odd Objects', 'Sandbags', 'Yoke', 'D-Balls', 'Sled', "Farmer's Handles"], 'Accessories': ['Box', 'Wall', 'Wall Ball', 'Jump Rope', 'AbMat', 'Bench', 'Resistance Bands', 'Weight Vest', 'Mat', 'Floor', 'Open Space', 'None']}
EQUIPMENT_ALIASES.update({'Carry-Gewichte (Art offen)': 'Odd Objects', 'Carry weights': 'Odd Objects', 'Carry weights (unspecified)': 'Odd Objects', 'Carry Weights': 'Odd Objects', 'Air Runner': 'Assault Runner', 'Skie Erg': 'Ski Erg', 'SkieErg': 'Ski Erg', 'Dip Barren': 'Dip Bars'})


# Keep public selection catalogues alphabetical; category and movement order remain deliberate.
FORMATS = sorted(FORMATS, key=str.casefold)
FOCUS_OPTIONS = sorted(FOCUS_OPTIONS, key=str.casefold)
EQUIPMENT_GROUPS = {name: sorted(values, key=str.casefold) for name, values in sorted(EQUIPMENT_GROUPS.items())}
EQUIPMENT_ALIASES.update({'Ski': 'Ski Erg', 'Rowert': 'Rower'})

def normalize_equipment(values):
    result = []
    for value in values:
        for part in value.split(','):
            label = part.strip()
            for _ in range(2):
                label = EQUIPMENT_ALIASES.get(label, label)
            if label and label not in result:
                result.append(label)
    return result
