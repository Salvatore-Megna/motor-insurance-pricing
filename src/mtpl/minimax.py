"""Exact certificates on archived decimal year-exposures and monetary totals.

The reported quantity is a radius of an identified set for historical
reweighting, not a probability interval. No random numbers or fitted models.
"""
from dataclasses import dataclass
from fractions import Fraction as Q

PLANS = ('A', 'B', 'C', 'D', 'E')


def require(condition, message):
    """Keep protections active under python -O."""
    if not condition:
        raise ValueError(message)


def dot(left, right):
    return sum((a * b for a, b in zip(left, right, strict=True)), Q())


def ratio(a, b):
    """Undefined relative measures are returned as None, never as zero."""
    return a / b if b != 0 else None


@dataclass(frozen=True)
class Portfolio:
    exposure: tuple
    predicted: tuple
    observed: tuple
    count: tuple

    def __post_init__(self):
        require(all(len(x) == 12 for x in (self.exposure, self.predicted, self.observed, self.count)),
                'Exactly twelve cells are needed')
        require(all(isinstance(x, (int, Q)) and not isinstance(x, bool)
                    for v in (self.exposure, self.predicted, self.observed, self.count) for x in v),
                'Read exact decimal or integer inputs')
        require(min(self.exposure) > 0 and min(self.observed) >= 0 and min(self.predicted) >= 0,
                'Invalid exposure or cost')
        require(all(int(x) == x and x > 0 for x in self.count), 'Counts must be positive integers')

    @property
    def total(self):
        return sum(self.exposure, Q())

    @property
    def balance(self):
        return sum(self.predicted, Q()) - sum(self.observed, Q())

    @property
    def rates(self):
        return tuple(Q(p-o)/e for p, o, e in zip(self.predicted, self.observed, self.exposure, strict=True))


def groups(plan):
    """A-E or integer 1..5, the number of included lower age bands."""
    if plan == 'A':
        return [tuple(range(12))]
    if plan == 'B':
        return [tuple((i, i+1)) for i in range(0, 12, 2)]
    if plan == 'C':
        return [tuple(range(j,12,2)) for j in (0,1)]
    if plan == 'D':
        return groups('B') + groups('C')
    if plan == 'E':
        return [(i,) for i in range(12)]
    if type(plan) is int and 1 <= plan <= 5:
        return [tuple(range(2*plan)), tuple(range(2*plan,12))]
    raise ValueError('Unknown information plan')


def observation(x, plan):
    return tuple(sum((x[i] for i in block), Q()) for block in groups(plan))


def _weighted_balance(rates, caps):
    """A minimizer of weighted absolute error and a matching primal witness.

    Place the whole movement ±h away from the median. Divide any residual
    linearly among ties so that the net movement is exactly zero.
    """
    require(len(rates) == len(caps) and min(caps) >= 0, 'Invalid capacities')
    half = sum(caps, Q()) / 2
    cumulative = Q()
    for k in sorted(range(len(rates)), key=rates.__getitem__):
        cumulative += caps[k]
        if cumulative >= half:
            median = rates[k]
            break
    signs = [(v > median) - (v < median) for v in rates]
    moved = dot(signs, caps)
    tied = sum((h for s, h in zip(signs, caps) if s == 0), Q())
    require(abs(moved) <= tied, 'Weighted median infeasible')
    x = tuple(h*s if s else (-moved*h/tied if tied else Q()) for s, h in zip(signs, caps))
    require(sum(x) == 0 and dot(x, rates) == dot(caps, [abs(r-median) for r in rates]),
            'Single-partition dual bound is not tight')
    return median, x


@dataclass(frozen=True)
class Certificate:
    radius: Q
    shift: tuple
    coefficients: tuple


def certificate(e, r, rho, plan):
    """Uniform radius over all feasible reports, with exact primal & dual proof."""
    require(len(e) == len(r) == 12 and min(e)>0 and 0 <= rho <= 1, 'Invalid radius or cells')
    h = tuple(rho*w for w in e)
    x = [Q()]*12
    c = []
    if plan == 'D':
        # A row's second cell moves opposite to its first. The BM constraint
        # leaves one zero sum across rows. The cheaper cell bears the dual error.
        pair = groups('B')
        d = [r[i]-r[j] for i,j in pair]
        capacities = [min(h[i],h[j]) for i,j in pair]
        slope, row = _weighted_balance(d, capacities)
        for (i,j), v in zip(pair, row):
            x[i], x[j] = v, -v
            c.append(r[j] if h[i] <= h[j] else r[i]-slope)
        c += [slope, Q()]
    else:
        for block in groups(plan):
            median, sub = _weighted_balance([r[i] for i in block], [h[i] for i in block])
            c.append(median)
            for i, v in zip(block, sub):
                x[i] = v
    require(sum(x)==0 and not any(observation(x, plan)), 'Visible or unbalanced movement')
    require(all(abs(dx) <= cap for dx, cap in zip(x,h)), 'Movement outside bounds')
    projection = [Q()]*12
    for weight, block in zip(c, groups(plan), strict=True):
        for i in block:
            projection[i] += weight
    dual_value = dot(h, [abs(u-v) for u,v in zip(r,projection)])
    require(dot(x,r)==dual_value and dual_value>=0, 'Primal and dual values differ')
    return Certificate(dual_value, tuple(x), tuple(c))


def _allocation_extremum(r, lower, upper, amount, maximize):
    """Endpoint of a bounded continuous allocation with one sum constraint."""
    require(all(a<=b for a,b in zip(lower,upper,strict=True)), 'Empty box')
    rest = amount - sum(lower)
    require(0 <= rest <= sum(upper)-sum(lower), 'Infeasible report')
    x = list(lower)
    for i in sorted(range(len(x)), key=r.__getitem__, reverse=maximize):
        add = min(rest, upper[i]-lower[i])
        x[i] += add
        rest -= add
    require(rest==0, 'Allocation did not close')
    return dot(x,r)


def fixed_report_interval(e, r, rho, plan, report):
    """Conditional endpoints for one particular observed exposure report."""
    require(len(e)==len(r)==12 and min(e)>0 and 0<=rho<=1, 'Invalid exposure scenario')
    require(len(report)==len(groups(plan)) and min(report)>=0, 'Invalid report schema')
    lower = [(1-rho)*v for v in e]
    upper = [(1+rho)*v for v in e]
    total = sum(e)
    if plan == 'D':
        ages, bm = report[:6], report[6:]
        require(sum(ages)==sum(bm)==total, 'Inconsistent margins')
        low, high, diff = [], [], []
        for amount, (i,j) in zip(ages,groups('B')):
            low.append(max(lower[i],amount-upper[j]))
            high.append(min(upper[i],amount-lower[j]))
            diff.append(r[i]-r[j])
        offset = dot(ages,r[1::2])
        return tuple(offset + _allocation_extremum(diff,low,high,bm[0],side) for side in (False,True))
    require(sum(report)==total, 'Inconsistent exposure total')
    def endpoint(side):
        value = Q()
        for block, amount in zip(groups(plan),report):
            take = lambda v:[v[i] for i in block]
            value += _allocation_extremum(take(r),take(lower),take(upper),amount,side)
        return value
    return endpoint(False), endpoint(True)


def shifted_example(e, rho):
    """A prespecified noncentral exposure vector with the same grand total."""
    require(min(e)>0 and len(e)==12 and 0<=rho<=1, 'Invalid illustrative shift')
    transfer = rho * min(e[0], e[-1]) / 2
    return (e[0]-transfer, *e[1:-1], e[-1]+transfer)


def threshold(total_radius, age_radius, total):
    """Signed upper bound. A negative value means no feasible epsilon."""
    require(total>0 and total_radius>=age_radius>=0, 'Invalid halving inputs')
    return (total_radius-2*age_radius)/total


def asymmetric(low, high, q):
    """Penalize understating claim risk, i.e. *overstating* signed P−O."""
    require(low<=high and q>=1, 'Invalid interval or loss ratio')
    center, radius = Q(low+high)/2, Q(high-low)/2
    shift = (q-1)*radius/(q+1)
    t, reverse = center-shift, center+shift
    loss = 2*q*radius/(q+1)
    require(low<=t<=high and q*(t-low) == high-t == loss, 'Asymmetric balance failed')
    require(reverse-low == q*(high-reverse) == loss, 'Reverse cost balance failed')
    return t, reverse, loss
