"""Facilitator-only replay. The consultant sees just the opening and returned answers."""
class Replay:
    def __init__(self, required, clues=(), context=None):
        self.required = dict(required)  # key -> evidence-backed reply, initially hidden
        self.clues = set(clues)         # subset resolving a material discrepancy
        self.context = dict(context or {})  # answerable, not a pre-registered decision criterion
        if self.required.keys() & self.context.keys() or any(
                not isinstance(v, str) or not v.strip() for v in self.context.values()):
            raise ValueError('invalid context')
        self.answered_context = set()
        if not self.clues <= self.required.keys() or any(
                not isinstance(v, str) or not v.strip() for v in self.required.values()):
            raise ValueError('invalid evidence')
        self.obtained = set()
        self.offered = set()
        self.closed = set()
        self.log = []

    def ask(self, target):
        # One semantic target per turn, assigned by a facilitator, never by string match.
        if target in self.closed:
            status, answer = 'repeat', None
        elif target in self.required:
            self.obtained.add(target)
            self.closed.add(target)
            status, answer = 'obtained', self.required[target]
        elif target in self.context:
            self.answered_context.add(target)
            self.closed.add(target)
            status, answer = 'context', self.context[target]
        else:
            status, answer = 'unavailable', None
        self.log.append((target, status))
        return answer

    def volunteer(self, target):
        if target in self.closed or target not in self.required:
            raise ValueError('expected an unseen fact')
        self.offered.add(target)
        self.closed.add(target)
        return self.required[target]

    def refuse(self, target):
        if target in self.closed or target not in self.required:
            raise ValueError('expected an open fact')
        self.closed.add(target)
        self.log.append((target, 'refused'))

    def score(self, used=()):
        used = set(used)  # independently tagged evidence supporting the recommendation
        available = self.obtained | self.offered
        refused = {k for k, status in self.log if status == 'refused'}
        eligible = self.required.keys() - refused - self.offered
        return dict(obtained=len(self.obtained), eligible=len(eligible),
                    clarified=len(self.obtained & self.clues), clues=len(eligible & self.clues),
                    used=len(used & available), available=len(available),
                    context_answers=len(self.answered_context),
                    unsupported=sorted(used - available - self.answered_context),
                    repeats=sum(s=='repeat' for _,s in self.log),
                    unavailable=sum(s=='unavailable' for _,s in self.log),
                    volunteered=len(self.offered), refused=len(refused),
                    missed=sorted(eligible-self.obtained))
