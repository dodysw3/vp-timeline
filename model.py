#!/usr/bin/env python3
"""Consensus-Deference Game (CDG) prediction model.

Generalises seat-count voting to mufakat bodies: the winner is the Nash-bargaining
consensus pair member, with deference as a signalling move. Returns a probability
for a candidate given faction support, patron preference and deference signal.
"""
import math

B = {"faction": 1.2, "patron": 1.0, "defer": 1.4, "consensus": 0.6}

def cdg_prior(faction=0.0, patron=0.0, defer=0.0, consensus=True):
    z = B["faction"]*faction + B["patron"]*patron + B["defer"]*defer + (B["consensus"] if consensus else 0.0)
    return 1/(1+math.exp(-z))

def split(f1, f2, p1, p2, d1, d2, consensus=True):
    """Normalise two candidates' CDG utilities into probabilities summing to 1."""
    a = cdg_prior(f1, p1, d1, consensus); b = cdg_prior(f2, p2, d2, consensus)
    t = a + b or 1.0
    return round(100*a/t), round(100*b/t)

if __name__ == "__main__":
    # pre-decision example: Sugiono party-backed but defer-prone; Amran executor, patron-wanted
    print("Sugiono/Amran:", split(0.8, 0.2, 0.6, 0.8, 0.7, 0.1))
