from .event_set import EventSet
from .sonic_event import SonicEvent
from .utils import truncate
import random as rd
import numpy as np
import copy

class Section:
    def __init__(self, event_set, rhythmic_unit=1, temporal_rule=lambda: 1, offset=0):
        self.event_set = event_set
        self.ru = rhythmic_unit
        self.temporal_rule = temporal_rule
        self.events_list = []
        self.duration = 0
        self.offset = offset

    def generate_offsets(self):
        intervals = [int(self.temporal_rule()) for _ in range(len(self.event_set))]
        return intervals

    def generate_section(self):
        intervals = self.generate_offsets()
        elements = copy.deepcopy(list([e for e in self.event_set]))


        for i in range(len(intervals)):
            self.events_list.append(elements.pop(rd.randint(0,len(self.event_set)-i-1)))
            self.events_list[i].assign_offset(sum(intervals[:i]) * self.ru)
            self.events_list[i].u = (sum(intervals[:i+1])-sum(intervals[:i]))*self.ru if i<len(intervals)-1 else self.events_list[i-1].u

        self.duration = (sum(intervals)*self.ru) + self.events_list[-1].u if len(self.events_list)>0 else 0

class SetOrientedSection(Section):
    def __init__(self, event_set, rhythmic_unit=1, offset=0):
        super().__init__(event_set=event_set, rhythmic_unit=rhythmic_unit, offset=offset)
    
    def generate_offsets(self):
        if len(self.event_set.durs)==0:
            return [1]*len(self.event_set)
        else:
            i=0
            intervals = []
            while(i<len(self.event_set)):
                actual = rd.choice(list(self.event_set.durs))
                triplets = set([1/3, 2/3])

                if actual in triplets:
                    if len(self.event_set)-i>=3:
                        intervals += [actual, actual, actual]
                        i+=3
                    elif len(self.event_set.durs - triplets)>0:
                        actual = rd.choice(list(self.event_set.durs - triplets))
                        intervals.append(actual)
                        i+=1
                    else:
                        intervals += [1]*(len(self.event_set)-i)
                        i = len(self.event_set)
                else:
                    intervals.append(actual)
                    i+=1

            return intervals

class HermaSection(Section):
    def __init__(self, event_set, length, lambda_confs=[(16,1)], offset=0, dyn=80):
        e_set = copy.deepcopy(event_set)
        e_set.apply_dyn(dyn)
        super().__init__(e_set, offset=offset)
        self.lambda_confs = lambda_confs
        self.length = length
    
    def generate_offsets(self):
        clock = 0
        generator = np.random.default_rng()
        total_offsets = []
        for conf in self.lambda_confs:
            offsets = generator.uniform(clock, conf[0], int(conf[1]*(conf[0]-clock)))
            total_offsets+=[truncate(o, 2) for o in offsets]
            clock=conf[0]
        return total_offsets
    
    def generate_section(self):
        time_points = self.generate_offsets()
        while(len(time_points)>0):
            elements = copy.deepcopy([e for e in self.event_set])
            while(len(elements)>0 and len(time_points)>0):
                o = time_points.pop(rd.randint(0, len(time_points)-1))
                e = elements.pop(rd.randint(0, len(elements)-1))
                e.assign_offset(o)
                self.events_list.append(e)
        off_dict = dict()
        offsets = sorted(list(set([e.offset for e in self.events_list])))

        for i,o in enumerate(offsets):
            off_dict[o] = offsets[i+1]-offsets[i] if i<len(offsets)-1 else self.length-offsets[i]

        for i,e in enumerate(self.events_list):
            e.u = truncate(off_dict[e.offset], 2)
