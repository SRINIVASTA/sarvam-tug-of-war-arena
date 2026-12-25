from dataclasses import dataclass
import random
from typing import List


@dataclass
class MathProblem:
    question: str
    answer: str
    choices: List[str]
    topic: str


class MathEngine:

    @staticmethod
    def generate(level: str) -> MathProblem:
        # --- SCHOOL LEVELS (Class 1–10) ---
        if level == "Class 1 (Add & Subtract ≤ 10)":
            a, b = random.randint(0, 25), random.randint(0, 25)
            op = random.choice(["+", "-"])
            if op == "-" and a < b:
                a, b = b, a
            ans = a + b if op == "+" else a - b
            return MathEngine._int_choices(f"{a} {op} {b}", ans, "Number Sense")

        elif level == "Class 2-5 (Operations & Mult/Div)":
            op = random.choice(["+", "-", "×", "÷"])
            if op == "×":
                a, b = random.randint(3, 18), random.randint(3, 15)
                ans = a * b
            elif op == "÷":
                b = random.randint(2, 15)
                ans = random.randint(3, 18)
                a = b * ans
            else:
                a, b = random.randint(15, 95), random.randint(5, 45)
                if op == "-" and a < b:
                    a, b = b, a
                ans = a + b if op == "+" else a - b
            return MathEngine._int_choices(f"{a} {op} {b}", ans, "Arithmetic")

        elif level == "Class 6-8 (Percentages & Algebra)":
            if random.choice([True, False]):
                pct = random.choice([5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 80])
                base = random.choice([20, 40, 60, 80, 100, 120, 140, 160, 180, 200, 240, 300])
                ans = int((pct / 100) * base)
                return MathEngine._int_choices(f"{pct}% of {base}", ans, "Percentages")
            x = random.randint(2, 15)
            m = random.randint(2, 9)
            c = random.randint(1, 25)
            return MathEngine._int_choices(f"Solve x: {m}x + {c} = {m*x + c}", x, "Algebra")

        elif level == "Class 9-10 (Quadratics, Coord Geometry & Trig)":
            mode = random.choice(["quad", "coord", "trig_10"])
            if mode == "quad":
                r1, r2 = random.randint(1, 10), random.randint(1, 10)
                b_coef = -(r1 + r2)
                c_coef = r1 * r2
                ans = r1 + r2
                return MathEngine._int_choices(
                    f"Sum of roots: x² {b_coef}x + {c_coef} = 0", ans, "Quadratic Equations"
                )
            elif mode == "coord":
                x1, y1 = random.randint(0, 5), random.randint(0, 5)
                dx, dy = random.choice([(3, 4), (6, 8), (5, 12), (8, 15), (9, 12), (12, 16)])
                x2, y2 = x1 + dx, y1 + dy
                ans = int((dx**2 + dy**2) ** 0.5)
                return MathEngine._int_choices(
                    f"Distance between ({x1},{y1}) & ({x2},{y2})", ans, "Coordinate Geometry"
                )
            else:
                k = random.randint(2, 25)
                if random.choice([True, False]):
                    return MathEngine._int_choices(
                        f"Value of {k}·sec²A - {k}·tan²A", k, "Class 10 Trig"
                    )
                return MathEngine._int_choices(
                    f"Value of {k}·sin²θ + {k}·cos²θ", k, "Class 10 Trig"
                )
        # --- INTERMEDIATE (Class 11–12 Groups) ---
        elif level == "Inter - MPC (Calculus, Matrices & Trig)":
            mode = random.choice(["det", "deriv", "trig"])
            if mode == "det":
                a, b = random.randint(1, 9), random.randint(1, 9)
                c, d = random.randint(1, 9), random.randint(1, 9)
                ans = a * d - b * c
                return MathEngine._int_choices(
                    f"Det |[{a}, {b}], [{c}, {d}]|", ans, "Matrices", allow_neg=True
                )
            elif mode == "deriv":
                n = random.randint(2, 6)
                x = random.randint(1, 5)
                coef = random.randint(1, 4)
                ans = coef * n * (x ** (n - 1))
                return MathEngine._int_choices(f"d/dx ({coef}x^{n}) at x={x}", ans, "Calculus")
            else:
                k = random.randint(2, 20)
                return MathEngine._int_choices(
                    f"Evaluate {k}·(sin 30° + cos 60°)", k, "Trigonometry"
                )

        elif level == "Inter - BiPC (Genetics, pH & Bio-Calculations)":
            mode = random.choice(["ph", "poh", "atp", "chromosomes", "codons"])
            if mode == "ph":
                exp = random.randint(1, 6)
                return MathEngine._int_choices(
                    f"pH of 10^(-{exp}) M strong monoprotic acid", exp, "BiPC Chemistry"
                )
            elif mode == "poh":
                ph = random.randint(1, 13)
                return MathEngine._int_choices(
                    f"pOH of aqueous solution with pH = {ph}", 14 - ph, "BiPC Chemistry"
                )
            elif mode == "atp":
                gluc = random.randint(1, 15)
                return MathEngine._int_choices(
                    f"Net ATP from glycolysis of {gluc} glucose", gluc * 2, "Cell Respiration"
                )
            elif mode == "chromosomes":
                n_val = random.randint(4, 30)
                return MathEngine._int_choices(
                    f"Diploid (2n) count if haploid n = {n_val}", n_val * 2, "Genetics"
                )
            else:
                aa = random.randint(5, 40)
                return MathEngine._int_choices(
                    f"mRNA bases coding for {aa} amino acids", aa * 3, "Molecular Biology"
                )

        elif level == "Inter - MEC / CEC (Commerce, Economics & Stats)":
            mode = random.choice(["si", "elasticity", "capital", "mean"])
            if mode == "si":
                p = random.choice([1000, 2000, 3000, 4000, 5000, 8000, 10000])
                r = random.choice([4, 5, 6, 8, 10, 12])
                t = random.randint(1, 5)
                return MathEngine._int_choices(
                    f"Simple Interest: P={p}, R={r}%, T={t}yr",
                    int((p * r * t) / 100),
                    "Financial Math",
                )
            elif mode == "elasticity":
                dp = random.choice([2, 4, 5, 10])
                ed = random.randint(1, 8)
                return MathEngine._int_choices(
                    f"Price Elasticity: %ΔQ={dp * ed}%, %ΔP={dp}%", ed, "Economics"
                )
            elif mode == "capital":
                liab = random.randint(10, 60)
                cap = random.randint(20, 90)
                return MathEngine._int_choices(
                    f"Assets = ₹{liab + cap}k, Liabilities = ₹{liab}k. Capital (₹k)?",
                    cap,
                    "Accountancy",
                )
            else:
                start = random.randint(5, 30)
                step = random.randint(2, 10)
                nums = [start + i * step for i in range(5)]
                return MathEngine._int_choices(
                    f"Mean of {', '.join(map(str, nums))}", nums[2], "Statistics"
                )

        # --- COMPETITIVE EXAMS (EAPCET, JEE & GATE) ---
        elif level == "Entrance - EAPCET / JEE (Vectors, Limits & Complex)":
            mode = random.choice(["vectors", "complex", "limit"])
            if mode == "vectors":
                a1, a2 = random.randint(1, 8), random.randint(1, 8)
                b1, b2 = random.randint(1, 8), random.randint(1, 8)
                return MathEngine._int_choices(
                    f"Dot product: ({a1}i + {a2}j) · ({b1}i + {b2}j)",
                    (a1 * b1) + (a2 * b2),
                    "Vector Algebra",
                )
            elif mode == "complex":
                k = random.randint(1, 6)
                x, y = random.choice([(3 * k, 4 * k), (5 * k, 12 * k), (8 * k, 15 * k)])
                return MathEngine._int_choices(
                    f"Modulus |{x} + {y}i|", int((x**2 + y**2) ** 0.5), "Complex Numbers"
                )
            else:
                a = random.randint(2, 25)
                b = random.randint(1, 10)
                return MathEngine._int_choices(
                    f"lim (x→0) [sin({a * b}x) / ({b}x)]", a, "Limits"
                )

        elif level == "Competitive - GATE (Engg Math & Aptitude)":
            mode = random.choice(["eigen", "aptitude", "trace"])
            if mode == "eigen":
                a, d = random.randint(1, 15), random.randint(1, 15)
                b, c = random.randint(1, 9), random.randint(1, 9)
                return MathEngine._int_choices(
                    f"Sum of eigenvalues of [[{a}, {b}], [{c}, {d}]]",
                    a + d,
                    "Linear Algebra",
                )
            elif mode == "aptitude":
                n = random.randint(5, 25)
                return MathEngine._int_choices(
                    f"Total handshakes among {n} people",
                    (n * (n - 1)) // 2,
                    "General Aptitude",
                )
            else:
                n = random.randint(2, 12)
                k = random.randint(1, 8)
                return MathEngine._int_choices(
                    f"Trace of {n}×{n} scalar matrix {k}·I", n * k, "Matrix Algebra"
                )
        # --- B.TECH (All Engineering Branches Separately) ---
        elif level == "B.Tech - CSE / IT (Discrete Math, Binary & Big-O)":
            mode = random.choice(["binary", "mod", "tree"])
            if mode == "binary":
                num = random.randint(8, 63)
                ans = bin(num)[2:]
                distractors = set()
                while len(distractors) < 3:
                    fake = bin(random.randint(8, 63))[2:]
                    if fake != ans:
                        distractors.add(fake)
                return MathEngine._str_choices(
                    f"Decimal {num} to Binary", ans, list(distractors), "Digital Logic"
                )
            elif mode == "mod":
                a = random.randint(25, 199)
                b = random.randint(4, 15)
                return MathEngine._int_choices(f"Compute: {a} mod {b}", a % b, "Discrete Math")
            else:
                h = random.randint(2, 10)
                return MathEngine._int_choices(
                    f"Max nodes in binary tree of height {h}",
                    (2 ** (h + 1)) - 1,
                    "Data Structures",
                )

        elif level == "B.Tech - ECE / EEE (Circuits, Signals & Laplace)":
            mode = random.choice(["ohm", "laplace_dynamic", "nyquist"])
            if mode == "ohm":
                i = random.randint(2, 15)
                r = random.randint(4, 25)
                return MathEngine._int_choices(
                    f"Voltage (V) if I = {i}A, R = {r}Ω", i * r, "Network Theory"
                )
            elif mode == "laplace_dynamic":
                a = random.randint(1, 30)
                return MathEngine._str_choices(
                    f"Laplace L{{e^(-{a}t)}}",
                    f"1/(s+{a})",
                    [f"1/(s-{a})", f"{a}/(s+{a})", f"s/(s+{a})"],
                    "Signals & Systems",
                )
            else:
                fm = random.randint(5, 50)
                return MathEngine._int_choices(
                    f"Nyquist rate (Hz) for signal fm = {fm} Hz", 2 * fm, "Signal Processing"
                )

        elif level == "B.Tech - Mechanical (Thermo, Fluids & Mechanics)":
            mode = random.choice(["force", "power", "pressure", "efficiency"])
            if mode == "force":
                m = random.randint(5, 30)
                a = random.randint(2, 15)
                return MathEngine._int_choices(
                    f"Force (N) for mass {m} kg, accel {a} m/s²", m * a, "Mechanics"
                )
            elif mode == "power":
                t = random.randint(10, 60)
                w = random.randint(5, 25)
                return MathEngine._int_choices(
                    f"Power (W) if Torque = {t} N·m, ω = {w} rad/s", t * w, "Machine Design"
                )
            elif mode == "pressure":
                h = random.randint(2, 25)
                return MathEngine._int_choices(
                    f"Hydrostatic pressure (kPa) at depth {h}m (g=10)",
                    int((1000 * 10 * h) / 1000),
                    "Fluid Mechanics",
                )
            else:
                t_low = random.choice([200, 250, 300, 350, 400, 450, 500, 600])
                eff = random.choice([20, 25, 40, 50, 60, 75, 80])
                t_high = int(t_low / (1 - eff / 100))
                return MathEngine._int_choices(
                    f"Carnot efficiency (%) for T_H={t_high}K, T_L={t_low}K",
                    eff,
                    "Thermodynamics",
                )

        elif level == "B.Tech - Civil (Structures, Concrete & Geotech)":
            mode = random.choice(["moment", "stress", "shear", "water"])
            if mode == "moment":
                p = random.randint(5, 30)
                length = random.randint(2, 12)
                return MathEngine._int_choices(
                    f"Cantilever max BM (kN·m): P={p} kN, L={length} m",
                    p * length,
                    "Structural Analysis",
                )
            elif mode == "stress":
                stress = random.randint(10, 60)
                area = random.randint(2, 10)
                return MathEngine._int_choices(
                    f"Stress (MPa) if Load = {stress * area} kN, Area = {area}000 mm²",
                    stress,
                    "Strength of Materials",
                )
            elif mode == "shear":
                w = random.randint(4, 20)
                length = random.randint(3, 12)
                return MathEngine._int_choices(
                    f"Cantilever max shear (kN): UDL={w} kN/m, L={length} m",
                    w * length,
                    "Structures",
                )
            else:
                cement = random.randint(50, 250)
                wc_percent = random.choice([40, 45, 50, 55, 60])
                return MathEngine._int_choices(
                    f"Water (kg) for {cement} kg cement at w/c = {wc_percent/100:.2f}",
                    int(cement * (wc_percent / 100)),
                    "Concrete Tech",
                )

        # --- BRAIN TRAINING & LOGICAL REASONING ---
        elif level == "Brain Training - Logical Reasoning & IQ Puzzles":
            mode = random.choice(["series", "coding", "clock"])
            if mode == "series":
                series_type = random.choice(["sq_plus", "arith", "geom"])
                if series_type == "sq_plus":
                    start = random.randint(1, 12)
                    seq = [n * n + 1 for n in range(start, start + 4)]
                    ans = (start + 4) ** 2 + 1
                elif series_type == "arith":
                    start = random.randint(2, 25)
                    diff = random.randint(3, 15)
                    seq = [start + i * diff for i in range(4)]
                    ans = start + 4 * diff
                else:
                    start = random.randint(1, 8)
                    seq = [start * (2**i) for i in range(4)]
                    ans = start * 16
                return MathEngine._int_choices(
                    f"Next in series: {', '.join(map(str, seq))}, ?", ans, "Number Series"
                )
            elif mode == "coding":
                words = [
                    "CAT", "BAT", "DOG", "SUN", "MAP", "PEN", "BOX", "WIN",
                    "TOP", "RED", "SKY", "NET", "CUP", "JET", "KEY", "OWL",
                    "RUN", "STAR", "CODE", "MATH", "PLAY", "TEAM", "GAME", "FAST",
                ]
                word = random.choice(words)
                return MathEngine._int_choices(
                    f"If A=1, B=2..., value of '{word}' =",
                    sum(ord(ch) - 64 for ch in word),
                    "Coding-Decoding",
                )
            else:
                hour = random.randint(1, 11)
                return MathEngine._int_choices(
                    f"Smaller clock angle (deg) at {hour}:00",
                    min(hour * 30, 360 - hour * 30),
                    "Clock Puzzles",
                )
        # --- NEW BHARAT & SARVAM AI STREAMS (4 Tracks) ---
        elif level == "Competitive - RRB / SSC / Banking Aptitude":
            mode = random.choice(["speed", "profit", "ratio", "age"])
            if mode == "speed":
                speed = random.choice([30, 40, 45, 50, 60, 75, 80, 90])
                hours = random.randint(2, 9)
                return MathEngine._int_choices(
                    f"A train runs at {speed} km/h for {hours} hours. Distance (km)?",
                    speed * hours,
                    "Speed & Distance",
                )
            elif mode == "profit":
                cp = random.choice([200, 300, 400, 500, 600, 800, 1000, 1200])
                pct = random.choice([10, 15, 20, 25, 30, 40])
                sp = cp + int(cp * pct / 100)
                return MathEngine._int_choices(
                    f"Bought for ₹{cp}, sold for ₹{sp}. Profit %?", pct, "Profit & Loss"
                )
            elif mode == "ratio":
                r1, r2 = random.randint(2, 5), random.randint(3, 7)
                mult = random.choice([10, 20, 25, 30, 40, 50])
                total = (r1 + r2) * mult
                return MathEngine._int_choices(
                    f"Divide ₹{total} in ratio {r1}:{r2}. Larger share (₹)?",
                    max(r1, r2) * mult,
                    "Ratio & Proportion",
                )
            else:
                son = random.randint(8, 22)
                mult = random.choice([2, 3, 4])
                yrs = random.randint(3, 10)
                father = son * mult
                return MathEngine._int_choices(
                    f"Father is {mult}× son's age ({son} yrs). Father's age after {yrs} yrs?",
                    father + yrs,
                    "Age Problems",
                )

        elif level == "Bilingual Word Problems (Real-Life Bharat Math)":
            mode = random.choice(["upi", "gst", "ticket", "milk"])
            if mode == "upi":
                bill = random.choice([150, 250, 350, 450, 500, 650, 800, 1000])
                cashback = random.choice([10, 15, 20, 25, 30, 50])
                return MathEngine._int_choices(
                    f"Shop bill is ₹{bill} and UPI cashback is ₹{cashback}. Net amount paid (₹)?",
                    bill - cashback,
                    "Digital Payments",
                )
            elif mode == "gst":
                base = random.choice([100, 200, 300, 400, 500, 800, 1000, 2000])
                gst = random.choice([5, 12, 18])
                return MathEngine._int_choices(
                    f"Item price is ₹{base} with {gst}% GST. Total bill amount (₹)?",
                    base + int(base * gst / 100),
                    "GST & Billing",
                )
            elif mode == "ticket":
                fare = random.choice([120, 150, 180, 220, 250, 300, 450])
                pax = random.randint(2, 8)
                return MathEngine._int_choices(
                    f"One metro/bus pass costs ₹{fare}. Total cost for {pax} passengers (₹)?",
                    fare * pax,
                    "Travel Math",
                )
            else:
                rate = random.choice([50, 54, 60, 64, 70, 72])
                days = random.choice([5, 10, 15, 20, 25, 30])
                return MathEngine._int_choices(
                    f"Milk costs ₹{rate}/litre. Cost of 1 litre daily for {days} days (₹)?",
                    rate * days,
                    "Daily Budget",
                )

        elif level == "B.Tech - AI & Data Science (ML Math & Neural Nets)":
            mode = random.choice(["dot", "relu", "accuracy", "params"])
            if mode == "dot":
                x1, x2 = random.randint(1, 6), random.randint(1, 6)
                w1, w2 = random.randint(1, 5), random.randint(1, 5)
                bias = random.randint(1, 10)
                return MathEngine._int_choices(
                    f"Neuron output (w·x + b): x=[{x1},{x2}], w=[{w1},{w2}], b={bias}",
                    x1 * w1 + x2 * w2 + bias,
                    "Neural Networks",
                )
            elif mode == "relu":
                val = random.randint(-25, 25)
                return MathEngine._int_choices(
                    f"Compute ReLU({val}) = max(0, {val})", max(0, val), "Activation Functions"
                )
            elif mode == "accuracy":
                total = random.choice([50, 100, 200, 250, 500])
                acc = random.choice([70, 76, 80, 84, 88, 90, 92, 96])
                correct = int(total * acc / 100)
                return MathEngine._int_choices(
                    f"Model got {correct}/{total} predictions right. Accuracy (%)?",
                    acc,
                    "Model Evaluation",
                )
            else:
                inp = random.randint(4, 16)
                out = random.randint(2, 8)
                return MathEngine._int_choices(
                    f"Dense layer weights + bias for {inp} inputs -> {out} neurons?",
                    inp * out + out,
                    "Deep Learning",
                )

        elif level == "Vedic Maths & Speed Calculation Tricks":
            mode = random.choice(["sq5", "mul11", "base1000", "mul99"])
            if mode == "sq5":
                tens = random.randint(1, 12)
                num = tens * 10 + 5
                return MathEngine._int_choices(
                    f"Vedic Square: {num}² = ?", num * num, "Ekadhikena Purvena"
                )
            elif mode == "mul11":
                num = random.randint(12, 89)
                return MathEngine._int_choices(
                    f"Vedic 11-Trick: {num} × 11 = ?", num * 11, "Rapid Multiplication"
                )
            elif mode == "base1000":
                sub = random.randint(111, 889)
                return MathEngine._int_choices(
                    f"Nikhilam Sutra: 1000 - {sub} = ?", 1000 - sub, "All From 9 Last From 10"
                )
            else:
                num = random.randint(12, 65)
                return MathEngine._int_choices(
                    f"Vedic 99-Trick: {num} × 99 = ?", num * 99, "Base-100 Subtraction"
                )

        else:
            raise ValueError(f"Unknown academic stream: {level}")

    @staticmethod
    def _int_choices(
        question: str, answer: int, topic: str, allow_neg: bool = False
    ) -> MathProblem:
        distractors = set()
        while len(distractors) < 3:
            offset = random.choice([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 10])
            fake = answer + offset
            if fake != answer and (allow_neg or fake >= 0):
                distractors.add(fake)
        choices = [str(answer)] + [str(d) for d in distractors]
        random.shuffle(choices)
        return MathProblem(
            question=question, answer=str(answer), choices=choices, topic=topic
        )

    @staticmethod
    def _str_choices(
        question: str, answer: str, distractors: List[str], topic: str
    ) -> MathProblem:
        choices = [answer] + distractors[:3]
        random.shuffle(choices)
        return MathProblem(
            question=question, answer=answer, choices=choices, topic=topic
        )
