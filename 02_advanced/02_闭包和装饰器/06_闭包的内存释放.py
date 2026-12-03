'''
演示闭包释放
'''

def outer():
    num = 100
    age = 20
    def inner():
        print(num)
        print(age)
    return inner

fn = outer()
# 查看自由变量名称
print(fn.__code__.co_freevars)
# 查看闭包中保存的变量对象
print(fn.__closure__)
fn = None

