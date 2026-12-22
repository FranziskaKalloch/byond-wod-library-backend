CATEGORIES = ['Workout', 'Skill', 'Strength', 'Conditioning', 'Endurance', 'Muscle Endurance']
GYM_TOPICS = ['Toes-to-Bar','Bar Muscle-up','Ring Muscle-up','Handstand Push-ups','Handstand Walk','Wall Walk','Rope Climb','Pull-up','Dip','Rings']
BARBELL_TOPICS = ['Snatch','Clean','Jerk','Front Squat','Back Squat','Overhead Squat','Deadlift','Thruster','Strict Press','Push Press']
TRAINING_TYPES = ['Skill','Strength','Conditioning','Mixed']
FORMATS = ['Sets and Reps', 'For Time', 'Rounds For Time', 'Chipper', 'EMOM', 'Ladder', 'AMRAP', 'Tabata']
LEGACY_SUPPORTED_FORMATS = ['Intervals','Continuous','Other','Sets / Reps']
COLLECTIONS = {'main':'Workouts','daily':'Daily Metcon','gymnastics':'Gymnastics','barbell':'Barbell'}
ENTRY_TYPES = {'workout':'Workout','skill':'Skill','strength':'Strength'}
DAILY_EQUIPMENT = ['Ruderergometer','Rower','Row','Bike','Echo Bike','Assault Bike','Air Bike','BikeErg','SkiErg','Ski Erg','Ski-Erg','Ergometer','Kurzhantel','Kurzhanteln','DB','Dumbbell','Dumbbells','Box','Springseil','Wand','Freie Strecke','Matte','Boden','Kein Equipment','Ohne Equipment','Eigengewicht','Bodyweight','Rig / Klimmzugstange','Klimmzugstange','Reck','Rig','Ringe']

LEGACY_FORMATS = {'Intervalle':'Intervals','Sätze / Wiederholungen':'Sets and Reps','Kontinuierlich':'Continuous','Sonstiges':'Other'}
EQUIPMENT_ALIASES = {'Langhantel':'Barbell','Langhanteln':'Barbell','Ruderergometer':'Rower','Rudern':'Row','Kurzhantel':'Dumbbell','Kurzhanteln':'Dumbbells','Springseil':'Jump Rope','Wand':'Wall','Freie Strecke':'Open Space','Kein Equipment':'None','Ohne Equipment':'None','Eigengewicht':'Bodyweight','Rig / Klimmzugstange':'Rig / Pull-up Bar','Klimmzugstange':'Pull-up Bar','Reck':'Pull-up Bar','Ringe':'Rings','Boden':'Floor','Carry-Gewichte (Art offen)':'Carry weights (unspecified)','Frontkniebeuge':'Front Squat','Ausfallschritt':'Lunge'}
DAILY_EQUIPMENT += ['Jump Rope','Wall','Open Space','None','Rig / Pull-up Bar','Pull-up Bar','Rings','Floor']
SCORE_OPTIONS = ['Total Time (lower is better)','Max Weight (higher is better)','Total Reps (higher is better)','Rounds + Reps (higher is better)','Total Distance (higher is better)']

LEGACY_CATEGORIES = {'Ausdauer': 'Endurance', 'Kraftausdauer': 'Muscle Endurance', 'Maximalkraft': 'Strength', 'Schnellkraft': 'Strength', 'Technik / Skill': 'Skill', 'Hypertrophie': 'Strength', 'Regeneration': 'Workout', 'Mixed Modal': 'Workout', 'Movement Conditioning': 'Conditioning', 'Gymnastic Bias': 'Workout', 'Barbell Bias': 'Workout', 'Strength Endurance': 'Muscle Endurance', 'Weightlifting': 'Strength', 'Functional Bodybuilding': 'Strength', 'Metcon': 'Conditioning', 'Odd Object': 'Workout'}

EQUIPMENT_ALIASES.update({'Dumbell': 'Dumbbells', 'Dumbells': 'Dumbbells', 'Dumbbell': 'Dumbbells', 'Kettlebell': 'Kettlebells', 'BikeErg': 'Bike Erg', 'SkiErg': 'Ski Erg', 'Ski-Erg': 'Ski Erg', 'D-Ball': 'D-Balls', 'Sandbag': 'Sandbags', 'Fan BIke': 'Fan Bike', 'Rig / Pull-up Bar': 'High Bar', 'Pull-up Bar': 'High Bar'})
DAILY_EQUIPMENT += ['High Bar','Low Bar','Bike Erg','Ski Erg','Fan Bike']

FOCUS_OPTIONS = ['Dumbbell', 'Engine', 'Longer Workouts', 'For Max Load', 'Sprints', 'Gymnastics', 'Grip Bias', 'Strength under Fatigue', 'Strength Conditioning', 'Lunges', 'Shoulder Bias', 'Skill', 'Squat', 'Absolute Strength', 'Carries', 'Overhead Work', 'Intervals', 'Midline', 'Weightlifting', 'Bodyweight', 'Erg', 'Muscle Endurance', 'Functional Bodybuilding', 'Barbell Cycling', 'Mixed Modal Muscle Endurance']
FOCUS_ALIASES = {'DB': 'Dumbbell', 'Dumbbells': 'Dumbbell', 'Gymnastic': 'Gymnastics', 'Grip': 'Grip Bias', 'Kraft unter Vorermüdung': 'Strength under Fatigue', 'Strength under Fatigue*': 'Strength under Fatigue', 'Strength Conditioning*': 'Strength Conditioning', 'Lunge': 'Lunges', 'Schulter': 'Shoulder Bias', 'Carrys': 'Carries', 'Carry': 'Carries', 'Tragen': 'Carries', 'Überkopf': 'Overhead Work', 'Intervalle': 'Intervals', 'Maximalkraft': 'Absolute Strength', 'Seilspringen': 'Jump Rope', 'Unterbrechungen': 'Interruptions', 'Kraftausdauer': 'Muscle Endurance'}

EQUIPMENT_GROUPS = {'Cardio': ['Rower', 'Fan Bike', 'Bike Erg', 'Ski Erg', 'Echo Bike', 'Assault Bike', 'Assault Runner'], 'Free Weights': ['Dumbbells', 'Kettlebells', 'Barbell', 'Weight Plates'], 'Gymnastics': ['High Bar', 'Low Bar', 'Rings', 'Rope', 'GHD', 'Parallettes', 'Dip Bars'], 'Odd Objects': ['Odd Objects', 'Sandbags', 'Yoke', 'D-Balls', 'Sled', "Farmer's Handles"], 'Accessories': ['Box', 'Wall', 'Wall Ball', 'Jump Rope', 'AbMat', 'Bench', 'Resistance Bands', 'Weight Vest', 'Mat', 'Floor', 'Open Space', 'None']}
EQUIPMENT_ALIASES.update({'Carry-Gewichte (Art offen)': 'Odd Objects', 'Carry weights': 'Odd Objects', 'Carry weights (unspecified)': 'Odd Objects', 'Carry Weights': 'Odd Objects', 'Air Runner': 'Assault Runner', 'Skie Erg': 'Ski Erg', 'SkieErg': 'Ski Erg', 'Dip Barren': 'Dip Bars'})
DAILY_EQUIPMENT += ['Assault Runner']
