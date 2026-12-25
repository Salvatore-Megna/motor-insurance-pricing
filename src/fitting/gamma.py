"""Custom log-link Gamma loss used in the separate severity experiment."""
import math


class GammaObjective:
    """Negative derivatives of L(eta,y)=eta+y*exp(-eta), with log link."""

    def calc_ders_range(self, approxes, targets, weights):
        result = []
        for i in range(len(targets)):
            ratio = targets[i] * math.exp(-approxes[i])
            w = 1.0 if weights is None else weights[i]
            result.append((w * (ratio - 1.0), -w * ratio))
        return result


class GammaMetric:

    def is_max_optimal(self):
        return False

    def evaluate(self, approxes, target, weight):
        total, denom = (0.0, 0.0)
        for i in range(len(target)):
            w = 1.0 if weight is None else weight[i]
            ratio = target[i] * math.exp(-approxes[0][i])
            total += w * 2.0 * (ratio - 1.0 - math.log(ratio))
            denom += w
        return (total, denom)

    def get_final_error(self, error, weight):
        return error / weight
