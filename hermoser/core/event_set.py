import numpy as np
from .utils import prod
import math
import copy

PRIME_LIST = []

def prime_list():
    if len(PRIME_LIST)==0:
        for x in range(2,128):
            prime = True
            for y in range(2, int(np.sqrt(x)+1)):
                if x%y==0:
                    prime = False
            if prime:
                PRIME_LIST.append(x)
    return PRIME_LIST

class EventSet():
    def __init__(self, event_list, label):
        self.list = list()
        self.label = label
        self.create_set(event_list)
    
    def create_set(self, event_list):
        for e in event_list:
            if e not in self:
                self.list.append(e)

    def apply_dyn(self, dyn):
        for e in self.list:
            e.g = dyn
    
    def __iter__(self):
        return (e for e in self.list)
        
    def __contains__(self, item):
        for e in self.list:
            if e==item:
                return True
        return False
    
    def __len__(self):
        return len(self.list)
    
    def __add__(self, o):
        return EventSet(self.list+[e for e in o.list if e not in self], f'{self.label}+{o.label}')
    
    def __sub__(self, o):
        label = f'{self.label}-{o.label}' if len(o.label)<=1 else f'{self.label}-({o.label})'
        return EventSet([e for e in self if e not in o], label)
    
    def __mul__(self, o):
        lb1 = self.label if len(self.label) == 1 else f'({self.label})'
        lb2 = o.label if len(o.label) == 1 else f'({o.label})'
        return EventSet([e for e in self if e in o], f'{lb1}*{lb2}')
    
    def __str__(self):
        message = "**********EVENT SET - DYN: "+str(self.dyn)+" ***********\n"
        return message + '\n'.join([e.__str__() for e in self])
    

class FullSet(EventSet):
    def __init__(self, event_list, label, durs, base=2, dyn_vector=set()):
        super().__init__(event_list, label)
        
        self.durs = durs
        self.base = base
        self.dyn_vector = dyn_vector
        
        self.apply_dyn()


    def apply_dyn(self):
            
        primes = prime_list()

        i_list = list(range(7)) if len(self.dyn_vector)==0 else self.dyn_vector
        indexed_primes = [primes[i] for i in i_list]

        real_dyn = int(math.log(prod(indexed_primes), self.base))

        for e in self.list:
            e.g = real_dyn

        self.dyn=real_dyn
    
    
    def __add__(self, o):
        new = copy.deepcopy(self.list + [e for e in o.list if e not in self])
        dv = self.dyn_vector.union(o.dyn_vector)
        durs = self.durs.union(o.durs)
        return FullSet(new, f'{self.label}+{o.label}', durs, base=self.base, dyn_vector=dv)
    
    def __sub__(self, o):
        new = copy.deepcopy([e for e in self if e not in o])
        dv = self.dyn_vector - o.dyn_vector
        durs = self.durs - o.durs
        label = f'{self.label}-{o.label}' if len(o.label)<=1 else f'{self.label}-({o.label})'
        return FullSet(new, label, durs, base=self.base, dyn_vector=dv)
    
    def __mul__(self, o):
        new = copy.deepcopy([e for e in self if e in o])
        dv = self.dyn_vector.intersection(o.dyn_vector)
        durs = self.durs.intersection(o.durs)
        lb1 = self.label if len(self.label) == 1 else f'({self.label})'
        lb2 = o.label if len(o.label) == 1 else f'({o.label})'
        return FullSet(new, f'{lb1}*{lb2}', durs, base=self.base, dyn_vector=dv)