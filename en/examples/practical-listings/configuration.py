"""Configuration policy of the book's four-slot bank, before tool invocation."""
def bank(count,mode):
    if type(count) is not int or not 0<=count<=4:
        raise ValueError('N must be an integer in 0..4')
    if type(mode) is not int or mode not in (0,1):
        raise ValueError('MODE must be COPY=0 or INVERT=1')
    return count,mode
