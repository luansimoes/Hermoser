from midiutil import MIDIFile
from .sonic_event import SonicEvent
import music21 as m21
from scamp import Session, wait
import operator
import json

# TODO : Fazer com SCAMP
# TODO : Mudar vetor de origem
class HermaLikePiece:
    def __init__(self, file_name, origin=(60, 0, 0), temporal_rule=lambda:1, tempo=60):
        self.temporal_rule = temporal_rule
        self.sections = []
        self.events_list = []
        self.midi_stream = MIDIFile(2)
        self.file_name = file_name
        self.origin = origin
        self.tempo=tempo

        self.session = Session(self.tempo)

    def add_section(self, section):
        self.sections.append(section)

    def set_sections(self, sections):
        self.sections = sections

    def run_composer(self, sequential=False):

        self.generate_vectors(seq=sequential)
        self.export_mxl(seq=sequential)
        #self.transform_vectors_into_midi()
        #self.midi_to_piano_roll()
        #self.transform_vectors_into_mxl()

    def transform_vectors_into_midi(self):
        print([e for e in self.events_list if e.g==0])

        self.midi_stream.addTempo(0,0,self.tempo)
        events_list = sorted(self.events_list, key=operator.attrgetter('offset'))
        for i, e in enumerate(events_list):
            if i!= len(events_list)-1 and events_list[i].offset==events_list[i+1].offset:
                events_list[i+1].track += 1
            self.midi_stream.addNote(e.track, e.channel, e.h+self.origin[0], e.offset, e.u+self.origin[2], e.g+self.origin[1])

        with open(self.file_name+".mid", "wb") as output_file:
            self.midi_stream.writeFile(output_file)

        with open(f'{self.file_name}.json', "w+") as json_file:
            section_sets = {section.event_set.label : [event.to_list() for event in section.event_set] for section in self.sections}
            dumped_content = json.dumps(section_sets)
            json_file.write(dumped_content)
        
    
    # Supõe que um evento sonoro já é gerado pela seção com h, g, u corretos 
    # E um offset correto dentro da seção
    def generate_vectors(self, seq):
        
        offset = 0
        for section in self.sections:
            if len(section.event_set)!=0:
                #text = m21.expressions.TextExpression('Transição')

                section.generate_section()
                section.offset = offset if seq else section.offset
                events = map(lambda e: SonicEvent(e.h, e.g, e.u, offset=e.offset+section.offset, track=e.track, channel=e.channel), section.events_list)
                self.events_list.extend(events)
                offset += section.duration

    # Supõe que um evento sonoro já é gerado pela seção com h, g, u corretos 
    # E um offset correto dentro da seção
    def export_mxl(self, seq, ts='4/4'):

        s = m21.stream.Part()

        ts = m21.meter.TimeSignature(ts)
        bar_dur = ts.barDuration.quarterLength
        
        offset = 0
        measures = []

        global_m = m21.stream.Measure(number=1)
        global_m.append(ts)
        global_m.append(m21.tempo.MetronomeMark(number=self.tempo))

        def process_seq_section(section):
            
            #s.insert(offset, section.event_set.label)

            curr_m = global_m

            section.generate_section()
            section.offset = offset

            ocup = 0.0

            for e in section.events_list:
                h, g, u = self.origin[0]+e.h, self.origin[1]+e.g, self.origin[2]+e.u

                notes = []

                while u >= 1e-9:
                    left_space = bar_dur - ocup
                    if left_space <= 1e-9:
                        measures.append(curr_m)
                        curr_m = m21.stream.Measure(number=len(measures)+1)
                        ocup = 0.0
                        left_space = bar_dur

                    #TODO: intensidade
                    to_complete = min(u, left_space)
                    note = m21.note.Note(h, quarterLength=to_complete)
                    curr_m.append(note)
                    notes.append(note)
                    u -= to_complete
                    ocup += to_complete
                        
                if len(notes) > 1:
                    notes[0].tie = m21.tie.Tie('start')

                    for i in range(1, len(notes)-1):   
                        notes[i].tie = m21.tie.Tie('continue')

                    notes[-1].tie =  m21.tie.Tie('stop')

            if len(curr_m) > 0:
                curr_m.append(m21.note.Rest(quarterLength=(bar_dur-ocup)))
                measures.append(curr_m)

        def process_pll_section(section):
            pass


        for section in self.sections:
            if len(section.event_set)!=0:
                if seq:
                    process_seq_section(section)
                else:
                    process_pll_section(section)
                offset += section.duration

                global_m = m21.stream.Measure(number=len(measures)+1)

        for m in measures:
            s.append(m)

        s.write('musicxml', fp=f'{self.file_name}.xml')
