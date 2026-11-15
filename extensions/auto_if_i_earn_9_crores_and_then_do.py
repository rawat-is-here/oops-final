import os
import sys
import math

def calculate_fd_earnings():
    """
    Calculate FD earnings based on the user's query.
    User earns 9 crores, does FDs of 1.5 CR each.
    We need to calculate how much they can earn "willingly without doing anything" (i.e., passive income from FDs).
    
    Assumptions:
    - 9 crores total income
    - 1.5 crores per FD
    - Number of FDs = 9 / 1.5 = 6 FDs
    - Typical FD interest rate in India: ~7% per annum (conservative estimate)
    - FD tenure: 1 year (standard)
    - Interest is compounded annually or simple interest (FDs typically use simple interest or quarterly compounding)
    
    Let's calculate:
    - Total amount invested in FDs: 9 crores (assuming all 9 crores are put into FDs)
    - Or maybe they earn 9 crores and put 1.5 crores into FDs?
    
    Re-reading: "if I earn 9 crores and then do fds of 1.5 CR East"
    "East" might be a phonetic variation or typo. Could mean "each" or just part of the phrase.
    
    Most likely interpretation:
    - Earns 9 crores
    - Puts 1.5 crores into FDs (or multiple FDs of 1.5 crores each)
    - Wants to know passive income from these FDs
    
    Let's assume:
    - Total FD investment: 9 crores (all earnings put into FDs)
    - Or: 1.5 crores in FDs
    
    Given the ambiguity, let's calculate for both scenarios and present the most likely one.
    
    Most common interpretation: They earn 9 crores and invest in FDs of 1.5 crores each.
    Number of FDs = 9 / 1.5 = 6
    Total investment = 9 crores
    
    FD interest rate: Let's use 7% per annum (typical for 1-year FDs in India)
    
    Simple interest calculation:
    Interest = Principal * Rate * Time
    Interest = 9,00,00,000 * 0.07 * 1 = 63,00,000 = 63 lakhs
    
    With quarterly compounding (more accurate for FDs):
    A = P * (1 + r/n)^(n*t)
    Where r = 0.07, n = 4 (quarterly), t = 1
    A = 9,00,00,000 * (1 + 0.07/4)^4
    A = 9,00,00,000 * (1.0175)^4
    A = 9,00,00,000 * 1.071859
    A = 9,64,67,310
    Interest = 64,67,310 = ~64.67 lakhs
    
    Let's present this calculation clearly.
    """
    
    # Input values
    total_earnings = 9 * 10000000  # 9 crores in rupees
    fd_amount_each = 1.5 * 10000000  # 1.5 crores in rupees
    interest_rate = 0.07  # 7% per annum
    tenure_years = 1
    compounding_frequency = 4  # Quarterly compounding
    
    # Calculate number of FDs
    num_fds = total_earnings / fd