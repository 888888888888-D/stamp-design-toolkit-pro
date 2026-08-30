"""
数学表达式解析器
支持基本运算和常用数学函数的表达式求值
"""

import math
import re
from typing import Optional


class ExpressionParser:
    """数学表达式解析器"""

    FUNCTIONS = {
        'sin': math.sin,
        'cos': math.cos,
        'tan': math.tan,
        'sqrt': math.sqrt,
        'log': math.log10,
        'ln': math.log,
        'abs': abs,
        'asin': math.asin,
        'acos': math.acos,
        'atan': math.atan,
        'exp': math.exp,
        'ceil': math.ceil,
        'floor': math.floor,
        'rad': math.radians,
        'deg': math.degrees,
    }

    CONSTANTS = {
        'pi': math.pi,
        'e': math.e,
    }

    OPERATORS = {'+', '-', '*', '/', '^', '%'}

    def __init__(self):
        self._token_pattern = re.compile(
            r'(\d+\.?\d*|\.\d+|[a-zA-Z_]\w*|[+\-*/^%()]|<=|>=|!=|==|[<>]=?)'
        )

    def parse(self, expression: str) -> list:
        """解析表达式为token列表"""
        tokens = []
        expr = expression.replace(' ', '')
        for match in self._token_pattern.finditer(expr):
            token = match.group(1)
            tokens.append(token)
        return tokens

    def _to_postfix(self, tokens: list) -> list:
        """将中缀表达式转为后缀表达式（逆波兰表示法）"""
        precedence = {'+': 1, '-': 1, '*': 2, '/': 2, '%': 2, '^': 3}
        output = []
        stack = []

        for i, token in enumerate(tokens):
            if self._is_number(token):
                output.append(token)
            elif token in self.CONSTANTS:
                output.append(token)
            elif token in self.FUNCTIONS:
                stack.append(token)
            elif token == '(':
                stack.append(token)
            elif token == ',':
                while stack and stack[-1] != '(':
                    output.append(stack.pop())
            elif token == ')':
                while stack and stack[-1] != '(':
                    output.append(stack.pop())
                if stack:
                    stack.pop()  # 弹出 '('
                if stack and stack[-1] in self.FUNCTIONS:
                    output.append(stack.pop())
            elif token in self.OPERATORS:
                if token == '-' and (i == 0 or tokens[i - 1] in '({[,' or tokens[i - 1] in self.OPERATORS):
                    output.append('0')  # 处理一元负号
                while stack and stack[-1] != '(' and stack[-1] not in self.FUNCTIONS:
                    op = stack[-1]
                    if op in precedence and precedence.get(op, 0) >= precedence.get(token, 0):
                        output.append(stack.pop())
                    else:
                        break
                stack.append(token)
            else:
                output.append(token)

        while stack:
            output.append(stack.pop())

        return output

    def _is_number(self, s: str) -> bool:
        try:
            float(s)
            return True
        except ValueError:
            return False

    def evaluate(self, expression: str, variables: Optional[dict] = None) -> float:
        """求值表达式

        Args:
            expression: 数学表达式字符串
            variables: 变量字典，如 {'x': 10, 'y': 20}

        Returns:
            计算结果
        """
        if variables is None:
            variables = {}

        tokens = self.parse(expression)
        postfix = self._to_postfix(tokens)
        return self._eval_postfix(postfix, variables)

    def _eval_postfix(self, postfix: list, variables: dict) -> float:
        stack = []

        for token in postfix:
            if self._is_number(token):
                stack.append(float(token))
            elif token in self.CONSTANTS:
                stack.append(self.CONSTANTS[token])
            elif token in self.FUNCTIONS:
                if len(stack) < 1:
                    raise ValueError(f"函数 '{token}' 缺少参数")
                arg = stack.pop()
                stack.append(self.FUNCTIONS[token](arg))
            elif token in self.OPERATORS:
                if len(stack) < 2:
                    raise ValueError(f"运算符 '{token}' 缺少操作数")
                b = stack.pop()
                a = stack.pop()
                if token == '+':
                    stack.append(a + b)
                elif token == '-':
                    stack.append(a - b)
                elif token == '*':
                    stack.append(a * b)
                elif token == '/':
                    if b == 0:
                        raise ValueError("除数为零")
                    stack.append(a / b)
                elif token == '^':
                    if a < 0 and not float(b).is_integer():
                        raise ValueError("负底数的分数次幂会产生复数")
                    stack.append(a ** b)
                elif token == '%':
                    if b == 0:
                        raise ValueError("取模运算除数为零")
                    stack.append(a % b)
            elif token in variables:
                stack.append(float(variables[token]))
            else:
                raise ValueError(f"未识别的标识符: '{token}'")

        if len(stack) != 1:
            raise ValueError(f"表达式求值异常: 栈中剩余 {len(stack)} 个值")

        return stack[0]
