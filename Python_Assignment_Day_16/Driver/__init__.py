import functools

def res(x,y):
    return x if x > y else y


num = [1,3,4,7,9,2,0,54,67,92,16]

print(functools.reduce(res,num))