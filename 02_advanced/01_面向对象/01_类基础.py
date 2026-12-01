class Student():
    pass

s1 = Student()
s2 = Student()

print(f's1: {s1}')
print(f's2: {s2}')

s1.name = 'guisan'
s1.age = 18

print(f's1.age : {s1.age}')
print(f's1.name : {s1.name}')
# s2因为没有添加属性，所以不能通过属性访问
# print(f's2.age : {s2.age}')

