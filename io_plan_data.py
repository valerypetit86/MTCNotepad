"""Mise en page des plans de câblage BI / BO MTC80/86 (feuilles « exemple » des modèles du service),
extraite par un script : styles, cellules fixes, fusions, dimensions, tracé des cavaliers d'adresse.
Ne pas modifier à la main. Les cases « Variable » sont vides : io_plans.py les remplit."""

BI = {'cells': [('A1', 0, None), ('B1', 1, 'z'), ('C1', 2, None), ('D1', 2, None), ('E1', 3, None), ('F1', 1, 'b'),
           ('G1', 2, None), ('H1', 2, None), ('I1', 3, None), ('J1', 4, 'd'), ('K1', 5, None), ('L1', 5, None),
           ('M1', 6, None), ('A2', 7, None), ('B2', 8, 'N° entrée'), ('C2', 9, 'Connexion interne'),
           ('D2', 9, 'Connexion externe'), ('E2', 10, 'Cable/Fil'), ('F2', 8, 'N° entrée'),
           ('G2', 9, 'Connexion interne'), ('H2', 9, 'Connexion externe'), ('I2', 10, 'Cable/Fil'),
           ('J2', 8, 'N° entrée'), ('K2', 9, 'Connexion interne'), ('L2', 9, 'Connexion externe'),
           ('M2', 10, 'Cable/Fil'), ('O2', 11, None), ('P2', 11, None), ('Q2', 11, None), ('A3', 7, None),
           ('B3', 12, 'Variable'), ('C3', 13, None), ('D3', 13, None), ('E3', 14, None), ('F3', 12, 'Variable'),
           ('G3', 13, None), ('H3', 13, None), ('I3', 14, None), ('J3', 12, 'Variable'), ('K3', 13, None),
           ('L3', 13, None), ('M3', 14, None), ('O3', 11, None), ('P3', 11, None), ('Q3', 11, None), ('A4', 7, None),
           ('B4', 15, None), ('C4', 16, None), ('D4', 16, None), ('E4', 17, None), ('F4', 15, None), ('G4', 16, None),
           ('H4', 16, None), ('I4', 17, None), ('J4', 15, None), ('K4', 16, None), ('L4', 16, None), ('M4', 17, None),
           ('O4', 11, None), ('P4', 11, None), ('Q4', 11, None), ('A5', 18, 32), ('B5', 19, None), ('C5', 20, None),
           ('D5', 20, None), ('E5', 21, None), ('F5', 19, None), ('G5', 20, None), ('H5', 20, None), ('I5', 21, None),
           ('J5', 19, None), ('K5', 20, None), ('L5', 20, None), ('M5', 21, None), ('O5', 0, None), ('P5', 0, None),
           ('Q5', 0, None), ('R5', 0, '0 - 7'), ('S5', 22, '8 - 15'), ('T5', 0, '16 - 31'), ('A6', 23, None),
           ('B6', 24, None), ('C6', 25, None), ('D6', 25, None), ('E6', 26, None), ('F6', 24, None), ('G6', 25, None),
           ('H6', 25, None), ('I6', 26, None), ('J6', 24, None), ('K6', 25, None), ('L6', 25, None), ('M6', 26, None),
           ('O6', 27, 'DEBOUNCE'), ('P6', 28, None), ('Q6', 29, None), ('R6', 30, None), ('S6', 30, None),
           ('T6', 30, None), ('A7', 23, None), ('B7', 24, None), ('C7', 25, None), ('D7', 25, None), ('E7', 26, None),
           ('F7', 24, None), ('G7', 25, None), ('H7', 25, None), ('I7', 26, None), ('J7', 24, None), ('K7', 25, None),
           ('L7', 25, None), ('M7', 26, None), ('O7', 0, None), ('P7', 0, None), ('Q7', 0, 'z30'), ('R7', 0, 'd28'),
           ('S7', 0, 'b28'), ('T7', 0, 'z28'), ('A8', 31, 30), ('B8', 32, None), ('C8', 33, None), ('D8', 33, None),
           ('E8', 34, None), ('F8', 35, None), ('G8', 36, None), ('H8', 36, None), ('I8', 37, None), ('J8', 35, None),
           ('K8', 36, None), ('L8', 36, None), ('M8', 37, None), ('O8', 0, None), ('P8', 0, None), ('Q8', 0, None),
           ('R8', 0, None), ('S8', 0, None), ('T8', 0, None), ('A9', 23, None), ('B9', 38, None), ('C9', 39, None),
           ('D9', 39, None), ('E9', 40, None), ('F9', 24, None), ('G9', 25, None), ('H9', 25, None), ('I9', 26, None),
           ('J9', 24, None), ('K9', 25, None), ('L9', 25, None), ('M9', 26, None), ('O9', 0, None), ('P9', 0, None),
           ('Q9', 0, None), ('R9', 0, '0 - 7'), ('S9', 41, '8 - 15'), ('T9', 0, '16 - 31'), ('A10', 42, None),
           ('B10', 43, None), ('C10', 44, None), ('D10', 44, None), ('E10', 45, None), ('F10', 46, None),
           ('G10', 47, None), ('H10', 47, None), ('I10', 48, None), ('J10', 46, None), ('K10', 47, None),
           ('L10', 47, None), ('M10', 48, None), ('O10', 27, 'NAMUR'), ('P10', 28, None), ('Q10', 49, None),
           ('R10', 30, None), ('S10', 30, None), ('T10', 30, None), ('A11', 23, 28), ('B11', 50, None),
           ('C11', 51, None), ('D11', 51, None), ('E11', 52, None), ('F11', 50, None), ('G11', 51, None),
           ('H11', 51, None), ('I11', 52, None), ('J11', 50, None), ('K11', 51, None), ('L11', 51, None),
           ('M11', 52, None), ('O11', 0, None), ('P11', 0, None), ('Q11', 0, 'z24'), ('R11', 0, 'd26'),
           ('S11', 0, 'b26'), ('T11', 0, 'z26'), ('A12', 23, None), ('B12', 50, None), ('C12', 51, None),
           ('D12', 51, None), ('E12', 52, None), ('F12', 50, None), ('G12', 51, None), ('H12', 51, None),
           ('I12', 52, None), ('J12', 50, None), ('K12', 51, None), ('L12', 51, None), ('M12', 52, None),
           ('O12', 0, None), ('P12', 0, None), ('Q12', 0, None), ('R12', 0, None), ('S12', 0, None), ('T12', 0, None),
           ('A13', 23, None), ('B13', 50, None), ('C13', 51, None), ('D13', 51, None), ('E13', 52, None),
           ('F13', 50, None), ('G13', 51, None), ('H13', 51, None), ('I13', 52, None), ('J13', 50, None),
           ('K13', 51, None), ('L13', 51, None), ('M13', 52, None), ('O13', 53, 'Common for Address / Debounce :'),
           ('P13', 53, None), ('Q13', 53, None), ('R13', 53, None), ('S13', 29, None), ('T13', 0, None),
           ('A14', 31, 26), ('B14', 54, None), ('C14', 55, None), ('D14', 55, None), ('E14', 56, None),
           ('F14', 54, None), ('G14', 55, None), ('H14', 55, None), ('I14', 56, None), ('J14', 54, None),
           ('K14', 55, None), ('L14', 55, None), ('M14', 56, None), ('O14', 53, 'Common for Namur :'),
           ('P14', 53, None), ('Q14', 53, None), ('R14', 53, None), ('S14', 49, None), ('T14', 0, None),
           ('A15', 23, None), ('B15', 57, None), ('C15', 58, None), ('D15', 58, None), ('E15', 59, None),
           ('F15', 57, None), ('G15', 58, None), ('H15', 58, None), ('I15', 59, None), ('J15', 57, None),
           ('K15', 58, None), ('L15', 58, None), ('M15', 59, None), ('O15', 0, None), ('P15', 0, None),
           ('Q15', 0, None), ('R15', 0, None), ('S15', 0, None), ('T15', 0, None), ('A16', 42, None),
           ('B16', 60, None), ('C16', 61, None), ('D16', 61, None), ('E16', 62, None), ('F16', 60, None),
           ('G16', 61, None), ('H16', 61, None), ('I16', 62, None), ('J16', 60, None), ('K16', 61, None),
           ('L16', 61, None), ('M16', 62, None), ('A17', 31, 24), ('B17', 63, None), ('C17', 64, None),
           ('D17', 64, None), ('E17', 65, None), ('F17', 66, None), ('G17', 67, None), ('H17', 67, None),
           ('I17', 68, None), ('J17', 69, None), ('K17', 67, None), ('L17', 67, None), ('M17', 68, None),
           ('A18', 23, None), ('B18', 70, None), ('C18', 71, None), ('D18', 71, None), ('E18', 72, None),
           ('F18', 73, '+5V'), ('G18', 74, None), ('H18', 74, None), ('I18', 75, None), ('J18', 76, None),
           ('K18', 74, None), ('L18', 74, None), ('M18', 75, None), ('A19', 42, None), ('B19', 77, None),
           ('C19', 78, None), ('D19', 78, None), ('E19', 79, None), ('F19', 73, None), ('G19', 80, None),
           ('H19', 80, None), ('I19', 81, None), ('J19', 82, None), ('K19', 80, None), ('L19', 80, None),
           ('M19', 81, None), ('A20', 31, 22), ('B20', 66, '27'), ('C20', 67, None), ('D20', 67, None),
           ('E20', 68, None), ('F20', 66, '30'), ('G20', 67, None), ('H20', 67, None), ('I20', 68, None),
           ('J20', 66, None), ('K20', 67, None), ('L20', 67, None), ('M20', 68, None), ('O20', 83, 32),
           ('P20', 83, '/BI/XX'), ('Q20', 84, None), ('R20', 85, None), ('A21', 23, None), ('B21', 86, None),
           ('C21', 74, None), ('D21', 74, None), ('E21', 75, None), ('F21', 86, None), ('G21', 74, None),
           ('H21', 74, None), ('I21', 75, None), ('J21', 87, '+15V'), ('K21', 74, None), ('L21', 74, None),
           ('M21', 75, None), ('O21', 83, 33), ('P21', 83, '/BI/XX'), ('Q21', 84, 'z30 -d32'), ('R21', 85, None),
           ('A22', 23, None), ('B22', 86, None), ('C22', 80, None), ('D22', 80, None), ('E22', 81, None),
           ('F22', 86, None), ('G22', 80, None), ('H22', 80, None), ('I22', 81, None), ('J22', 73, None),
           ('K22', 80, None), ('L22', 80, None), ('M22', 81, None), ('O22', 83, 34), ('P22', 83, '/BI/XX'),
           ('Q22', 84, 'z30 -b32'), ('R22', 85, None), ('A23', 31, 20), ('B23', 66, '26'), ('C23', 67, None),
           ('D23', 67, None), ('E23', 68, None), ('F23', 66, '31'), ('G23', 67, None), ('H23', 67, None),
           ('I23', 68, None), ('J23', 88, '28'), ('K23', 67, None), ('L23', 67, None), ('M23', 68, None),
           ('O23', 83, 35), ('P23', 83, '/BI/XX'), ('Q23', 84, 'z30 -b32 -d32'), ('R23', 85, None), ('A24', 23, None),
           ('B24', 86, None), ('C24', 74, None), ('D24', 74, None), ('E24', 75, None), ('F24', 86, None),
           ('G24', 74, None), ('H24', 74, None), ('I24', 75, None), ('J24', 86, None), ('K24', 74, None),
           ('L24', 74, None), ('M24', 75, None), ('O24', 83, 36), ('P24', 83, '/BI/XX'), ('Q24', 84, 'z30 -z32'),
           ('R24', 85, None), ('A25', 42, None), ('B25', 86, None), ('C25', 80, None), ('D25', 80, None),
           ('E25', 81, None), ('F25', 86, None), ('G25', 80, None), ('H25', 80, None), ('I25', 81, None),
           ('J25', 86, None), ('K25', 80, None), ('L25', 80, None), ('M25', 81, None), ('O25', 83, 37),
           ('P25', 83, '/BI/XX'), ('Q25', 84, 'z30 -z32 -d32'), ('R25', 85, None), ('A26', 23, 18), ('B26', 66, '29'),
           ('C26', 67, None), ('D26', 67, None), ('E26', 68, None), ('F26', 66, '25'), ('G26', 67, None),
           ('H26', 67, None), ('I26', 68, None), ('J26', 88, '24'), ('K26', 67, None), ('L26', 67, None),
           ('M26', 68, None), ('O26', 83, 38), ('P26', 83, '/BI/XX'), ('Q26', 84, 'z30 -z32 -b32'), ('R26', 85, None),
           ('A27', 23, None), ('B27', 86, None), ('C27', 74, None), ('D27', 74, None), ('E27', 75, None),
           ('F27', 86, None), ('G27', 74, None), ('H27', 74, None), ('I27', 75, None), ('J27', 86, None),
           ('K27', 74, None), ('L27', 74, None), ('M27', 75, None), ('O27', 83, 39), ('P27', 83, '/BI/XX'),
           ('Q27', 84, 'z30 -z32 -b32 -d32'), ('R27', 85, None), ('A28', 23, None), ('B28', 86, None),
           ('C28', 80, None), ('D28', 80, None), ('E28', 81, None), ('F28', 86, None), ('G28', 80, None),
           ('H28', 80, None), ('I28', 81, None), ('J28', 86, None), ('K28', 80, None), ('L28', 80, None),
           ('M28', 81, None), ('O28', 83, 40), ('P28', 83, '/BI/XX'), ('Q28', 84, 'z30 -d30'), ('R28', 85, None),
           ('A29', 31, 16), ('B29', 66, '18'), ('C29', 67, None), ('D29', 67, None), ('E29', 68, None),
           ('F29', 66, '23'), ('G29', 67, None), ('H29', 67, None), ('I29', 68, None), ('J29', 88, '21'),
           ('K29', 67, None), ('L29', 67, None), ('M29', 68, None), ('A30', 23, None), ('B30', 86, None),
           ('C30', 74, None), ('D30', 74, None), ('E30', 75, None), ('F30', 86, None), ('G30', 74, None),
           ('H30', 74, None), ('I30', 75, None), ('J30', 86, None), ('K30', 74, None), ('L30', 74, None),
           ('M30', 75, None), ('A31', 42, None), ('B31', 86, None), ('C31', 80, None), ('D31', 80, None),
           ('E31', 81, None), ('F31', 86, None), ('G31', 80, None), ('H31', 80, None), ('I31', 81, None),
           ('J31', 86, None), ('K31', 80, None), ('L31', 80, None), ('M31', 81, None), ('O31', 89, '* = LIBRE'),
           ('P31', 90, None), ('Q31', 91, None), ('A32', 23, 14), ('B32', 66, '17'), ('C32', 67, None),
           ('D32', 67, None), ('E32', 68, None), ('F32', 66, '16'), ('G32', 67, None), ('H32', 67, None),
           ('I32', 68, None), ('J32', 88, '19'), ('K32', 67, None), ('L32', 67, None), ('M32', 68, None),
           ('O32', 92, None), ('P32', 93, None), ('Q32', 94, None), ('A33', 23, None), ('B33', 86, None),
           ('C33', 74, None), ('D33', 74, None), ('E33', 75, None), ('F33', 86, None), ('G33', 74, None),
           ('H33', 74, None), ('I33', 75, None), ('J33', 95, None), ('K33', 74, None), ('L33', 74, None),
           ('M33', 75, None), ('A34', 23, None), ('B34', 86, None), ('C34', 80, None), ('D34', 80, None),
           ('E34', 81, None), ('F34', 86, None), ('G34', 80, None), ('H34', 80, None), ('I34', 81, None),
           ('J34', 95, None), ('K34', 80, None), ('L34', 80, None), ('M34', 81, None), ('A35', 31, 12),
           ('B35', 66, '00'), ('C35', 67, None), ('D35', 67, None), ('E35', 68, None), ('F35', 66, '22'),
           ('G35', 67, None), ('H35', 67, None), ('I35', 68, None), ('J35', 66, '20'), ('K35', 67, None),
           ('L35', 67, None), ('M35', 68, None), ('A36', 23, None), ('B36', 86, None), ('C36', 74, None),
           ('D36', 74, None), ('E36', 75, None), ('F36', 86, None), ('G36', 74, None), ('H36', 74, None),
           ('I36', 75, None), ('J36', 86, None), ('K36', 74, None), ('L36', 74, None), ('M36', 75, None),
           ('A37', 42, None), ('B37', 86, None), ('C37', 80, None), ('D37', 80, None), ('E37', 81, None),
           ('F37', 86, None), ('G37', 80, None), ('H37', 80, None), ('I37', 81, None), ('J37', 86, None),
           ('K37', 80, None), ('L37', 80, None), ('M37', 81, None), ('A38', 23, 10), ('B38', 66, '06'),
           ('C38', 67, None), ('D38', 67, None), ('E38', 68, None), ('F38', 66, '05'), ('G38', 67, None),
           ('H38', 67, None), ('I38', 68, None), ('J38', 66, '01'), ('K38', 67, None), ('L38', 67, None),
           ('M38', 68, None), ('A39', 23, None), ('B39', 86, None), ('C39', 74, None), ('D39', 74, None),
           ('E39', 75, None), ('F39', 86, None), ('G39', 74, None), ('H39', 74, None), ('I39', 75, None),
           ('J39', 86, None), ('K39', 74, None), ('L39', 74, None), ('M39', 75, None), ('A40', 23, None),
           ('B40', 86, None), ('C40', 80, None), ('D40', 80, None), ('E40', 81, None), ('F40', 86, None),
           ('G40', 80, None), ('H40', 80, None), ('I40', 81, None), ('J40', 86, None), ('K40', 80, None),
           ('L40', 80, None), ('M40', 81, None), ('A41', 31, 8), ('B41', 66, '02'), ('C41', 67, None),
           ('D41', 67, None), ('E41', 68, None), ('F41', 66, '04'), ('G41', 67, None), ('H41', 67, None),
           ('I41', 68, None), ('J41', 66, '03'), ('K41', 67, None), ('L41', 67, None), ('M41', 68, None),
           ('A42', 23, None), ('B42', 86, None), ('C42', 74, None), ('D42', 74, None), ('E42', 75, None),
           ('F42', 86, None), ('G42', 74, None), ('H42', 74, None), ('I42', 75, None), ('J42', 86, None),
           ('K42', 74, None), ('L42', 74, None), ('M42', 75, None), ('A43', 42, None), ('B43', 86, None),
           ('C43', 80, None), ('D43', 80, None), ('E43', 81, None), ('F43', 86, None), ('G43', 80, None),
           ('H43', 80, None), ('I43', 81, None), ('J43', 86, None), ('K43', 80, None), ('L43', 80, None),
           ('M43', 81, None), ('A44', 23, 6), ('B44', 66, '09'), ('C44', 67, None), ('D44', 67, None),
           ('E44', 68, None), ('F44', 66, '08'), ('G44', 67, None), ('H44', 67, None), ('I44', 68, None),
           ('J44', 66, '07'), ('K44', 67, None), ('L44', 67, None), ('M44', 68, None), ('A45', 23, None),
           ('B45', 86, None), ('C45', 74, None), ('D45', 74, None), ('E45', 75, None), ('F45', 86, None),
           ('G45', 74, None), ('H45', 74, None), ('I45', 75, None), ('J45', 86, None), ('K45', 74, None),
           ('L45', 74, None), ('M45', 75, None), ('A46', 23, None), ('B46', 86, None), ('C46', 80, None),
           ('D46', 80, None), ('E46', 81, None), ('F46', 86, None), ('G46', 80, None), ('H46', 80, None),
           ('I46', 81, None), ('J46', 86, None), ('K46', 80, None), ('L46', 80, None), ('M46', 81, None),
           ('A47', 31, 4), ('B47', 66, '11'), ('C47', 67, None), ('D47', 67, None), ('E47', 68, None),
           ('F47', 66, '14'), ('G47', 67, None), ('H47', 67, None), ('I47', 68, None), ('J47', 66, '13'),
           ('K47', 67, None), ('L47', 67, None), ('M47', 68, None), ('A48', 23, None), ('B48', 86, None),
           ('C48', 74, None), ('D48', 74, None), ('E48', 75, None), ('F48', 86, None), ('G48', 74, None),
           ('H48', 74, None), ('I48', 75, None), ('J48', 86, None), ('K48', 74, None), ('L48', 74, None),
           ('M48', 75, None), ('A49', 42, None), ('B49', 86, None), ('C49', 80, None), ('D49', 80, None),
           ('E49', 81, None), ('F49', 86, None), ('G49', 80, None), ('H49', 80, None), ('I49', 81, None),
           ('J49', 86, None), ('K49', 80, None), ('L49', 80, None), ('M49', 81, None), ('A50', 23, 2),
           ('B50', 66, '15'), ('C50', 67, None), ('D50', 67, None), ('E50', 68, None), ('F50', 66, '12'),
           ('G50', 67, None), ('H50', 67, None), ('I50', 68, None), ('J50', 66, '10'), ('K50', 67, None),
           ('L50', 67, None), ('M50', 68, None), ('A51', 23, None), ('B51', 86, None), ('C51', 74, None),
           ('D51', 74, None), ('E51', 75, None), ('F51', 86, None), ('G51', 74, None), ('H51', 74, None),
           ('I51', 75, None), ('J51', 86, None), ('K51', 74, None), ('L51', 74, None), ('M51', 75, None),
           ('A52', 96, None), ('B52', 97, None), ('C52', 98, None), ('D52', 98, None), ('E52', 99, None),
           ('F52', 97, None), ('G52', 98, None), ('H52', 98, None), ('I52', 99, None), ('J52', 97, None),
           ('K52', 98, None), ('L52', 98, None), ('M52', 99, None)],
 'cols': [(1, 1, 7.0, False), (2, 2, 15.42578125, False), (5, 5, 8.7109375, False), (6, 6, 14.140625, False),
          (9, 9, 7.42578125, False), (10, 10, 13.42578125, False), (13, 13, 9.140625, False)],
 'io': [(0, 'B36'), (1, 'J39'), (2, 'B42'), (3, 'J42'), (4, 'F42'), (5, 'F39'), (6, 'B39'), (7, 'J45'), (8, 'F45'),
        (9, 'B45'), (10, 'J51'), (11, 'B48'), (12, 'F51'), (13, 'J48'), (14, 'F48'), (15, 'B51'), (16, 'F33'),
        (17, 'B33'), (18, 'B30'), (19, 'J33'), (20, 'J36'), (21, 'J30'), (22, 'F36'), (23, 'F30'), (24, 'J27'),
        (25, 'F27'), (26, 'B24'), (27, 'B21'), (28, 'J24'), (29, 'B27'), (30, 'F21'), (31, 'F24')],
 'merges': ['I50:I52', 'K50:K52', 'L50:L52', 'M50:M52', 'B51:B52', 'F51:F52', 'J51:J52', 'A50:A52', 'C50:C52',
            'D50:D52', 'E50:E52', 'G50:G52', 'H50:H52', 'I47:I49', 'K47:K49', 'L47:L49', 'M47:M49', 'B48:B49',
            'F48:F49', 'J48:J49', 'A47:A49', 'C47:C49', 'D47:D49', 'E47:E49', 'G47:G49', 'H47:H49', 'I44:I46',
            'K44:K46', 'L44:L46', 'M44:M46', 'B45:B46', 'F45:F46', 'J45:J46', 'A44:A46', 'C44:C46', 'D44:D46',
            'E44:E46', 'G44:G46', 'H44:H46', 'I41:I43', 'K41:K43', 'L41:L43', 'M41:M43', 'B42:B43', 'F42:F43',
            'J42:J43', 'A41:A43', 'C41:C43', 'D41:D43', 'E41:E43', 'G41:G43', 'H41:H43', 'I38:I40', 'K38:K40',
            'L38:L40', 'M38:M40', 'B39:B40', 'F39:F40', 'J39:J40', 'A38:A40', 'C38:C40', 'D38:D40', 'E38:E40',
            'G38:G40', 'H38:H40', 'I35:I37', 'K35:K37', 'L35:L37', 'M35:M37', 'B36:B37', 'F36:F37', 'J36:J37',
            'A35:A37', 'C35:C37', 'D35:D37', 'E35:E37', 'G35:G37', 'H35:H37', 'I32:I34', 'K32:K34', 'L32:L34',
            'M32:M34', 'B33:B34', 'F33:F34', 'J33:J34', 'A32:A34', 'C32:C34', 'D32:D34', 'E32:E34', 'G32:G34',
            'H32:H34', 'I29:I31', 'K29:K31', 'L29:L31', 'M29:M31', 'B30:B31', 'F30:F31', 'J30:J31', 'A29:A31',
            'C29:C31', 'D29:D31', 'E29:E31', 'G29:G31', 'H29:H31', 'M26:M28', 'B27:B28', 'F27:F28', 'J27:J28',
            'A26:A28', 'C26:C28', 'D26:D28', 'E26:E28', 'G26:G28', 'H26:H28', 'A23:A25', 'C23:C25', 'D23:D25',
            'E23:E25', 'G23:G25', 'H23:H25', 'I26:I28', 'K26:K28', 'L26:L28', 'J18:J19', 'I17:I19', 'K17:K19',
            'I23:I25', 'K23:K25', 'L23:L25', 'M23:M25', 'B24:B25', 'F24:F25', 'J24:J25', 'A20:A22', 'C20:C22',
            'D20:D22', 'E20:E22', 'G20:G22', 'H20:H22', 'A17:A19', 'B17:E19', 'G17:G19', 'H17:H19', 'B21:B22',
            'F21:F22', 'F18:F19', 'A11:A13', 'B11:E13', 'F11:I13', 'J11:M13', 'O13:R13', 'A14:A16', 'B14:E16',
            'F14:I16', 'J14:M16', 'O14:R14', 'A5:A7', 'B5:E7', 'F5:I7', 'J5:M7', 'O6:P6', 'A8:A10', 'B8:E10',
            'F8:I10', 'J8:M10', 'O10:P10', 'O31:Q32', 'L2:L4', 'M2:M4', 'O2:Q4', 'B3:B4', 'F3:F4', 'J3:J4', 'B1:E1',
            'F1:I1', 'J1:M1', 'C2:C4', 'D2:D4', 'E2:E4', 'G2:G4', 'H2:H4', 'I2:I4', 'K2:K4', 'I20:I22', 'K20:K22',
            'L20:L22', 'M20:M22', 'J21:J22', 'L17:L19', 'M17:M19'],
 'rows': {},
 'styles': [('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="medium"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top style="medium"><color indexed="64" /></top><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top style="medium"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="medium"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top style="medium"><color indexed="64" /></top><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top style="medium"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="medium"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="medium"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top style="medium"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><b /><sz val="36" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme '
             'val="minor" /></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="medium"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="medium"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="medium"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="14" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top style="medium"><color indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="medium"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right /><top style="medium"><color indexed="64" /></top><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top style="medium"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '17'),
            ('<font><sz val="14" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="12" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right /><top style="thin"><color indexed="64" '
             '/></top><bottom style="thin"><color indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="12" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top style="thin"><color '
             'indexed="64" /></top><bottom style="thin"><color indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="14" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left /><right /><top style="thin"><color indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right /><top style="thin"><color indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="14" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top /><bottom style="thin"><color indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left /><right /><top /><bottom style="thin"><color indexed="64" /></bottom><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right /><top /><bottom style="thin"><color indexed="64" /></bottom><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightGrid" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightDown" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightDown" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightDown" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'left', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightHorizontal" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightHorizontal" /></fill>',
             '<border><left /><right /><top style="thin"><color indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightHorizontal" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightHorizontal" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightHorizontal" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightHorizontal" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightHorizontal" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightHorizontal" /></fill>',
             '<border><left /><right /><top /><bottom style="thin"><color indexed="64" /></bottom><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightHorizontal" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightGrid" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightGrid" /></fill>',
             '<border><left /><right /><top style="thin"><color indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightGrid" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightGrid" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightGrid" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightGrid" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightGrid" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightGrid" /></fill>',
             '<border><left /><right /><top /><bottom style="thin"><color indexed="64" /></bottom><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightGrid" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top /><bottom style="thin"><color indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top /><bottom style="thin"><color indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>', {}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>', {'horizontal': 'left'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>', {'wrapText': '1'}, '0'),
            ('<font><sz val="20" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right /><top style="thin"><color indexed="64" '
             '/></top><bottom /><diagonal /></border>',
             {'horizontal': 'center'}, '0'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top style="thin"><color indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center'}, '0'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right style="thin"><color indexed="64" /></right><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center'}, '0'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right /><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center'}, '0'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top /><bottom style="thin"><color indexed="64" /></bottom><diagonal '
             '/></border>',
             {'horizontal': 'center'}, '0'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right style="thin"><color indexed="64" /></right><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center'}, '0'),
            ('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="14" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top /><bottom style="medium"><color indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="20" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="medium"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top /><bottom style="medium"><color indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top /><bottom style="medium"><color indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49')]}

BO = {'cells': [('B1', 0, 'z'), ('C1', 1, None), ('D1', 1, None), ('E1', 2, None), ('F1', 0, 'b'), ('G1', 1, None),
           ('H1', 1, None), ('I1', 2, None), ('J1', 3, 'd'), ('K1', 4, None), ('L1', 4, None), ('M1', 5, None),
           ('A2', 6, None), ('B2', 7, 'N° entrée'), ('C2', 8, 'Connexion interne'), ('D2', 8, 'Connexion externe'),
           ('E2', 9, 'Cable/Fil'), ('F2', 7, 'N° entrée'), ('G2', 8, 'Connexion interne'),
           ('H2', 8, 'Connexion externe'), ('I2', 9, 'Cable/Fil'), ('J2', 7, 'N° entrée'),
           ('K2', 8, 'Connexion interne'), ('L2', 8, 'Connexion externe'), ('M2', 9, 'Cable/Fil'), ('A3', 6, None),
           ('B3', 10, 'Variable'), ('C3', 11, None), ('D3', 11, None), ('E3', 12, None), ('F3', 10, 'Variable'),
           ('G3', 11, None), ('H3', 11, None), ('I3', 12, None), ('J3', 10, 'Variable'), ('K3', 11, None),
           ('L3', 11, None), ('M3', 12, None), ('A4', 6, None), ('B4', 13, None), ('C4', 14, None), ('D4', 14, None),
           ('E4', 15, None), ('F4', 13, None), ('G4', 14, None), ('H4', 14, None), ('I4', 15, None), ('J4', 13, None),
           ('K4', 14, None), ('L4', 14, None), ('M4', 15, None), ('A5', 16, 32), ('B5', 17, None), ('C5', 18, None),
           ('D5', 18, None), ('E5', 19, None), ('F5', 18, None), ('G5', 18, None), ('H5', 18, None), ('I5', 19, None),
           ('J5', 17, None), ('K5', 18, None), ('L5', 18, None), ('M5', 19, None), ('A6', 20, None), ('B6', 21, None),
           ('C6', 22, None), ('D6', 22, None), ('E6', 23, None), ('F6', 22, None), ('G6', 22, None), ('H6', 22, None),
           ('I6', 23, None), ('J6', 21, None), ('K6', 22, None), ('L6', 22, None), ('M6', 23, None), ('A7', 20, None),
           ('B7', 21, None), ('C7', 22, None), ('D7', 22, None), ('E7', 23, None), ('F7', 22, None), ('G7', 22, None),
           ('H7', 22, None), ('I7', 23, None), ('J7', 21, None), ('K7', 22, None), ('L7', 22, None), ('M7', 23, None),
           ('A8', 24, 30), ('B8', 25, None), ('C8', 26, None), ('D8', 26, None), ('E8', 27, None), ('F8', 28, None),
           ('G8', 28, None), ('H8', 28, None), ('I8', 29, None), ('J8', 30, None), ('K8', 28, None), ('L8', 28, None),
           ('M8', 29, None), ('A9', 20, None), ('B9', 31, None), ('C9', 32, None), ('D9', 32, None), ('E9', 33, None),
           ('F9', 22, None), ('G9', 22, None), ('H9', 22, None), ('I9', 23, None), ('J9', 21, None), ('K9', 22, None),
           ('L9', 22, None), ('M9', 23, None), ('A10', 34, None), ('B10', 35, None), ('C10', 36, None),
           ('D10', 36, None), ('E10', 37, None), ('F10', 38, None), ('G10', 38, None), ('H10', 38, None),
           ('I10', 39, None), ('J10', 40, None), ('K10', 38, None), ('L10', 38, None), ('M10', 39, None),
           ('A11', 20, 28), ('B11', 41, None), ('C11', 42, None), ('D11', 42, None), ('E11', 43, None),
           ('F11', 44, None), ('G11', 44, None), ('H11', 44, None), ('I11', 45, None), ('J11', 41, None),
           ('K11', 42, None), ('L11', 42, None), ('M11', 43, None), ('A12', 20, None), ('B12', 41, None),
           ('C12', 42, None), ('D12', 42, None), ('E12', 43, None), ('F12', 44, None), ('G12', 44, None),
           ('H12', 44, None), ('I12', 45, None), ('J12', 41, None), ('K12', 42, None), ('L12', 42, None),
           ('M12', 43, None), ('A13', 46, None), ('B13', 47, None), ('C13', 48, None), ('D13', 48, None),
           ('E13', 49, None), ('F13', 50, None), ('G13', 50, None), ('H13', 50, None), ('I13', 51, None),
           ('J13', 47, None), ('K13', 48, None), ('L13', 48, None), ('M13', 49, None), ('A14', 52, 26),
           ('B14', 53, '02'), ('C14', 54, None), ('D14', 54, None), ('E14', 55, None), ('F14', 53, '01'),
           ('G14', 54, None), ('H14', 54, None), ('I14', 55, None), ('J14', 56, '00'), ('K14', 54, None),
           ('L14', 54, None), ('M14', 55, None), ('A15', 57, None), ('B15', 58, None), ('C15', 59, None),
           ('D15', 59, None), ('E15', 60, None), ('F15', 58, None), ('G15', 59, None), ('H15', 59, None),
           ('I15', 60, None), ('J15', 58, None), ('K15', 59, None), ('L15', 59, None), ('M15', 60, None),
           ('A16', 57, None), ('B16', 58, None), ('C16', 59, None), ('D16', 59, None), ('E16', 60, None),
           ('F16', 58, None), ('G16', 59, None), ('H16', 59, None), ('I16', 60, None), ('J16', 58, None),
           ('K16', 59, None), ('L16', 59, None), ('M16', 60, None), ('A17', 57, 24), ('B17', 61, '05'),
           ('C17', 59, None), ('D17', 59, None), ('E17', 60, None), ('F17', 61, '04'), ('G17', 59, None),
           ('H17', 59, None), ('I17', 60, None), ('J17', 62, '03'), ('K17', 59, None), ('L17', 59, None),
           ('M17', 60, None), ('A18', 57, None), ('B18', 58, None), ('C18', 59, None), ('D18', 59, None),
           ('E18', 60, None), ('F18', 58, None), ('G18', 59, None), ('H18', 59, None), ('I18', 60, None),
           ('J18', 58, None), ('K18', 59, None), ('L18', 59, None), ('M18', 60, None), ('A19', 57, None),
           ('B19', 58, None), ('C19', 59, None), ('D19', 59, None), ('E19', 60, None), ('F19', 58, None),
           ('G19', 59, None), ('H19', 59, None), ('I19', 60, None), ('J19', 58, None), ('K19', 59, None),
           ('L19', 59, None), ('M19', 60, None), ('A20', 57, 22), ('B20', 61, '08'), ('C20', 59, None),
           ('D20', 59, None), ('E20', 60, None), ('F20', 61, '07'), ('G20', 59, None), ('H20', 59, None),
           ('I20', 60, None), ('J20', 62, '06'), ('K20', 59, None), ('L20', 59, None), ('M20', 60, None),
           ('A21', 57, None), ('B21', 58, None), ('C21', 59, None), ('D21', 59, None), ('E21', 60, None),
           ('F21', 58, None), ('G21', 59, None), ('H21', 59, None), ('I21', 60, None), ('J21', 58, None),
           ('K21', 59, None), ('L21', 59, None), ('M21', 60, None), ('A22', 57, None), ('B22', 58, None),
           ('C22', 59, None), ('D22', 59, None), ('E22', 60, None), ('F22', 58, None), ('G22', 59, None),
           ('H22', 59, None), ('I22', 60, None), ('J22', 58, None), ('K22', 59, None), ('L22', 59, None),
           ('M22', 60, None), ('A23', 57, 20), ('B23', 61, '11'), ('C23', 59, None), ('D23', 59, None),
           ('E23', 60, None), ('F23', 61, '10'), ('G23', 59, None), ('H23', 59, None), ('I23', 60, None),
           ('J23', 62, '09'), ('K23', 59, None), ('L23', 59, None), ('M23', 60, None), ('A24', 57, None),
           ('B24', 58, None), ('C24', 59, None), ('D24', 59, None), ('E24', 60, None), ('F24', 58, None),
           ('G24', 59, None), ('H24', 59, None), ('I24', 60, None), ('J24', 58, None), ('K24', 59, None),
           ('L24', 59, None), ('M24', 60, None), ('A25', 57, None), ('B25', 58, None), ('C25', 59, None),
           ('D25', 59, None), ('E25', 60, None), ('F25', 58, None), ('G25', 59, None), ('H25', 59, None),
           ('I25', 60, None), ('J25', 58, None), ('K25', 59, None), ('L25', 59, None), ('M25', 60, None),
           ('A26', 57, 18), ('B26', 61, '14'), ('C26', 59, None), ('D26', 59, None), ('E26', 60, None),
           ('F26', 61, '13'), ('G26', 59, None), ('H26', 59, None), ('I26', 60, None), ('J26', 62, '12'),
           ('K26', 59, None), ('L26', 59, None), ('M26', 60, None), ('A27', 57, None), ('B27', 58, None),
           ('C27', 59, None), ('D27', 59, None), ('E27', 60, None), ('F27', 58, None), ('G27', 59, None),
           ('H27', 59, None), ('I27', 60, None), ('J27', 58, None), ('K27', 59, None), ('L27', 59, None),
           ('M27', 60, None), ('A28', 57, None), ('B28', 58, None), ('C28', 59, None), ('D28', 59, None),
           ('E28', 60, None), ('F28', 58, None), ('G28', 59, None), ('H28', 59, None), ('I28', 60, None),
           ('J28', 58, None), ('K28', 59, None), ('L28', 59, None), ('M28', 60, None), ('A29', 57, 16),
           ('B29', 61, '17'), ('C29', 59, None), ('D29', 59, None), ('E29', 60, None), ('F29', 61, '16'),
           ('G29', 59, None), ('H29', 59, None), ('I29', 60, None), ('J29', 62, '15'), ('K29', 59, None),
           ('L29', 59, None), ('M29', 60, None), ('A30', 57, None), ('B30', 58, None), ('C30', 59, None),
           ('D30', 59, None), ('E30', 60, None), ('F30', 58, None), ('G30', 59, None), ('H30', 59, None),
           ('I30', 60, None), ('J30', 58, None), ('K30', 59, None), ('L30', 59, None), ('M30', 60, None),
           ('A31', 57, None), ('B31', 58, None), ('C31', 59, None), ('D31', 59, None), ('E31', 60, None),
           ('F31', 58, None), ('G31', 59, None), ('H31', 59, None), ('I31', 60, None), ('J31', 58, None),
           ('K31', 59, None), ('L31', 59, None), ('M31', 60, None), ('A32', 57, 14), ('B32', 61, '20'),
           ('C32', 59, None), ('D32', 59, None), ('E32', 60, None), ('F32', 61, '19'), ('G32', 59, None),
           ('H32', 59, None), ('I32', 60, None), ('J32', 62, '18'), ('K32', 59, None), ('L32', 59, None),
           ('M32', 60, None), ('A33', 57, None), ('B33', 58, None), ('C33', 59, None), ('D33', 59, None),
           ('E33', 60, None), ('F33', 58, None), ('G33', 59, None), ('H33', 59, None), ('I33', 60, None),
           ('J33', 58, None), ('K33', 59, None), ('L33', 59, None), ('M33', 60, None), ('A34', 57, None),
           ('B34', 58, None), ('C34', 59, None), ('D34', 59, None), ('E34', 60, None), ('F34', 58, None),
           ('G34', 59, None), ('H34', 59, None), ('I34', 60, None), ('J34', 58, None), ('K34', 59, None),
           ('L34', 59, None), ('M34', 60, None), ('A35', 57, 12), ('B35', 61, '23'), ('C35', 59, None),
           ('D35', 59, None), ('E35', 60, None), ('F35', 61, '22'), ('G35', 59, None), ('H35', 59, None),
           ('I35', 60, None), ('J35', 61, '21'), ('K35', 59, None), ('L35', 59, None), ('M35', 60, None),
           ('A36', 57, None), ('B36', 58, None), ('C36', 59, None), ('D36', 59, None), ('E36', 60, None),
           ('F36', 58, None), ('G36', 59, None), ('H36', 59, None), ('I36', 60, None), ('J36', 58, None),
           ('K36', 59, None), ('L36', 59, None), ('M36', 60, None), ('A37', 57, None), ('B37', 58, None),
           ('C37', 59, None), ('D37', 59, None), ('E37', 60, None), ('F37', 58, None), ('G37', 59, None),
           ('H37', 59, None), ('I37', 60, None), ('J37', 58, None), ('K37', 59, None), ('L37', 59, None),
           ('M37', 60, None), ('A38', 57, 10), ('B38', 61, '26'), ('C38', 59, None), ('D38', 59, None),
           ('E38', 60, None), ('F38', 61, '25'), ('G38', 59, None), ('H38', 59, None), ('I38', 60, None),
           ('J38', 61, '24'), ('K38', 59, None), ('L38', 59, None), ('M38', 60, None), ('A39', 57, None),
           ('B39', 58, None), ('C39', 59, None), ('D39', 59, None), ('E39', 60, None), ('F39', 58, None),
           ('G39', 59, None), ('H39', 59, None), ('I39', 60, None), ('J39', 58, None), ('K39', 59, None),
           ('L39', 59, None), ('M39', 60, None), ('A40', 57, None), ('B40', 58, None), ('C40', 59, None),
           ('D40', 59, None), ('E40', 60, None), ('F40', 58, None), ('G40', 59, None), ('H40', 59, None),
           ('I40', 60, None), ('J40', 58, None), ('K40', 59, None), ('L40', 59, None), ('M40', 60, None),
           ('A41', 57, 8), ('B41', 61, '29'), ('C41', 59, None), ('D41', 59, None), ('E41', 60, None),
           ('F41', 61, '28'), ('G41', 59, None), ('H41', 59, None), ('I41', 60, None), ('J41', 61, '27'),
           ('K41', 59, None), ('L41', 59, None), ('M41', 60, None), ('A42', 57, None), ('B42', 63, None),
           ('C42', 59, None), ('D42', 59, None), ('E42', 60, None), ('F42', 58, None), ('G42', 59, None),
           ('H42', 59, None), ('I42', 60, None), ('J42', 58, None), ('K42', 59, None), ('L42', 59, None),
           ('M42', 60, None), ('A43', 57, None), ('B43', 63, None), ('C43', 59, None), ('D43', 59, None),
           ('E43', 60, None), ('F43', 58, None), ('G43', 59, None), ('H43', 59, None), ('I43', 60, None),
           ('J43', 58, None), ('K43', 59, None), ('L43', 59, None), ('M43', 60, None), ('A44', 57, 6),
           ('B44', 61, None), ('C44', 59, None), ('D44', 59, None), ('E44', 60, None), ('F44', 61, '31'),
           ('G44', 59, None), ('H44', 59, None), ('I44', 60, None), ('J44', 61, '30'), ('K44', 59, None),
           ('L44', 59, None), ('M44', 60, None), ('A45', 57, None), ('B45', 64, '+24V'), ('C45', 59, None),
           ('D45', 59, None), ('E45', 60, None), ('F45', 65, None), ('G45', 59, None), ('H45', 59, None),
           ('I45', 60, None), ('J45', 58, None), ('K45', 59, None), ('L45', 59, None), ('M45', 60, None),
           ('A46', 57, None), ('B46', 66, None), ('C46', 59, None), ('D46', 59, None), ('E46', 60, None),
           ('F46', 58, None), ('G46', 59, None), ('H46', 59, None), ('I46', 60, None), ('J46', 58, None),
           ('K46', 59, None), ('L46', 59, None), ('M46', 60, None), ('A47', 57, 4), ('B47', 61, None),
           ('C47', 59, None), ('D47', 59, None), ('E47', 60, None), ('F47', 61, None), ('G47', 59, None),
           ('H47', 59, None), ('I47', 60, None), ('J47', 61, None), ('K47', 59, None), ('L47', 59, None),
           ('M47', 60, None), ('A48', 57, None), ('B48', 64, '+24V'), ('C48', 59, None), ('D48', 59, None),
           ('E48', 60, None), ('F48', 64, '+24V'), ('G48', 59, None), ('H48', 59, None), ('I48', 60, None),
           ('J48', 64, '+24V'), ('K48', 59, None), ('L48', 59, None), ('M48', 60, None), ('A49', 57, None),
           ('B49', 66, None), ('C49', 59, None), ('D49', 59, None), ('E49', 60, None), ('F49', 66, None),
           ('G49', 59, None), ('H49', 59, None), ('I49', 60, None), ('J49', 66, None), ('K49', 59, None),
           ('L49', 59, None), ('M49', 60, None), ('A50', 57, 2), ('B50', 61, None), ('C50', 59, None),
           ('D50', 59, None), ('E50', 60, None), ('F50', 61, None), ('G50', 59, None), ('H50', 59, None),
           ('I50', 60, None), ('J50', 61, None), ('K50', 59, None), ('L50', 59, None), ('M50', 60, None),
           ('A51', 57, None), ('B51', 64, '+24V'), ('C51', 59, None), ('D51', 59, None), ('E51', 60, None),
           ('F51', 64, '+24V'), ('G51', 59, None), ('H51', 59, None), ('I51', 60, None), ('J51', 64, '+24V'),
           ('K51', 59, None), ('L51', 59, None), ('M51', 60, None), ('A52', 57, None), ('B52', 67, None),
           ('C52', 68, None), ('D52', 68, None), ('E52', 69, None), ('F52', 67, None), ('G52', 68, None),
           ('H52', 68, None), ('I52', 69, None), ('J52', 67, None), ('K52', 68, None), ('L52', 68, None),
           ('M52', 69, None)],
 'cols': [(1, 1, 8.0, False), (2, 2, 14.5703125, False), (4, 4, 9.140625, False), (5, 5, 6.85546875, False),
          (6, 6, 15.140625, False), (7, 7, 11.42578125, False), (8, 8, 8.85546875, False), (9, 9, 9.42578125, False),
          (10, 10, 14.0, False), (12, 12, 9.140625, False), (13, 13, 9.7109375, False)],
 'io': [(0, 'J15'), (1, 'F15'), (2, 'B15'), (3, 'J18'), (4, 'F18'), (5, 'B18'), (6, 'J21'), (7, 'F21'), (8, 'B21'),
        (9, 'J24'), (10, 'F24'), (11, 'B24'), (12, 'J27'), (13, 'F27'), (14, 'B27'), (15, 'J30'), (16, 'F30'),
        (17, 'B30'), (18, 'J33'), (19, 'F33'), (20, 'B33'), (21, 'J36'), (22, 'F36'), (23, 'B36'), (24, 'J39'),
        (25, 'F39'), (26, 'B39'), (27, 'J42'), (28, 'F42'), (29, 'B42'), (30, 'J45'), (31, 'F45')],
 'merges': ['L50:L52', 'K44:K46', 'L44:L46', 'M50:M52', 'B51:B52', 'F51:F52', 'J51:J52', 'M47:M49', 'A50:A52',
            'C50:C52', 'D50:D52', 'E50:E52', 'G50:G52', 'M44:M46', 'B45:B46', 'F45:F46', 'J45:J46', 'A47:A49',
            'C47:C49', 'D47:D49', 'E47:E49', 'G47:G49', 'H47:H49', 'I47:I49', 'K47:K49', 'L47:L49', 'B48:B49',
            'F48:F49', 'J48:J49', 'H50:H52', 'I50:I52', 'K50:K52', 'M41:M43', 'B42:B43', 'F42:F43', 'J42:J43',
            'A44:A46', 'C44:C46', 'D44:D46', 'E44:E46', 'G44:G46', 'H44:H46', 'I44:I46', 'A41:A43', 'C41:C43',
            'D41:D43', 'E41:E43', 'G41:G43', 'H41:H43', 'I41:I43', 'K41:K43', 'L41:L43', 'A38:A40', 'C38:C40',
            'D38:D40', 'E38:E40', 'G38:G40', 'H38:H40', 'I38:I40', 'K38:K40', 'L38:L40', 'A35:A37', 'C35:C37',
            'D35:D37', 'E35:E37', 'G35:G37', 'H35:H37', 'I35:I37', 'K35:K37', 'L35:L37', 'B36:B37', 'F36:F37',
            'J36:J37', 'E32:E34', 'G32:G34', 'H32:H34', 'I32:I34', 'K32:K34', 'L32:L34', 'M38:M40', 'B39:B40',
            'F39:F40', 'J39:J40', 'M35:M37', 'H26:H28', 'I26:I28', 'K26:K28', 'L26:L28', 'M32:M34', 'B33:B34',
            'F33:F34', 'J33:J34', 'A29:A31', 'C29:C31', 'D29:D31', 'E29:E31', 'G29:G31', 'H29:H31', 'I29:I31',
            'K29:K31', 'L29:L31', 'M29:M31', 'B30:B31', 'F30:F31', 'J30:J31', 'A32:A34', 'C32:C34', 'D32:D34',
            'K20:K22', 'L20:L22', 'M26:M28', 'B27:B28', 'F27:F28', 'J27:J28', 'A23:A25', 'C23:C25', 'D23:D25',
            'E23:E25', 'G23:G25', 'H23:H25', 'I23:I25', 'K23:K25', 'L23:L25', 'M23:M25', 'B24:B25', 'F24:F25',
            'J24:J25', 'A26:A28', 'C26:C28', 'D26:D28', 'E26:E28', 'G26:G28', 'M20:M22', 'B21:B22', 'F21:F22',
            'J21:J22', 'A17:A19', 'C17:C19', 'D17:D19', 'E17:E19', 'G17:G19', 'H17:H19', 'I17:I19', 'K17:K19',
            'L17:L19', 'M17:M19', 'B18:B19', 'F18:F19', 'J18:J19', 'A20:A22', 'C20:C22', 'D20:D22', 'E20:E22',
            'G20:G22', 'H20:H22', 'I20:I22', 'A14:A16', 'C14:C16', 'D14:D16', 'E14:E16', 'G14:G16', 'H14:H16',
            'I14:I16', 'K14:K16', 'L14:L16', 'M14:M16', 'B15:B16', 'F15:F16', 'J15:J16', 'L2:L4', 'M2:M4', 'B3:B4',
            'F3:F4', 'J3:J4', 'A5:A7', 'B5:E7', 'F5:I7', 'J5:M7', 'A8:A10', 'B8:E10', 'F8:I10', 'J8:M10', 'A11:A13',
            'B11:E13', 'F11:I13', 'J11:M13', 'B1:E1', 'F1:I1', 'J1:M1', 'C2:C4', 'D2:D4', 'E2:E4', 'G2:G4', 'H2:H4',
            'I2:I4', 'K2:K4'],
 'rows': {},
 'styles': [('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="medium"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top style="medium"><color indexed="64" /></top><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top style="medium"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="medium"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top style="medium"><color indexed="64" /></top><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top style="medium"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="medium"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="medium"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top style="medium"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="medium"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="medium"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="10" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="medium"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="14" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="medium"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="medium"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right /><top style="medium"><color indexed="64" /></top><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top style="medium"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="14" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="14" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left /><right /><top style="thin"><color indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right /><top style="thin"><color indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top style="thin"><color '
             'indexed="64" /></top><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="14" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left /><right /><top /><bottom style="thin"><color indexed="64" /></bottom><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightTrellis" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right /><top /><bottom style="thin"><color indexed="64" /></bottom><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="lightUp" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="solid"><fgColor indexed="65" /><bgColor indexed="64" '
             '/></patternFill></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="solid"><fgColor indexed="65" /><bgColor indexed="64" '
             '/></patternFill></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="solid"><fgColor indexed="65" /><bgColor indexed="64" '
             '/></patternFill></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><b /><sz val="36" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme '
             'val="minor" /></font>',
             '<fill><patternFill patternType="solid"><fgColor indexed="65" /><bgColor indexed="64" '
             '/></patternFill></fill>',
             '<border><left /><right /><top /><bottom /><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><b /><sz val="36" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme '
             'val="minor" /></font>',
             '<fill><patternFill patternType="solid"><fgColor indexed="65" /><bgColor indexed="64" '
             '/></patternFill></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom /><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="14" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom '
             'style="medium"><color indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="solid"><fgColor indexed="65" /><bgColor indexed="64" '
             '/></patternFill></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right /><top /><bottom '
             'style="medium"><color indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="solid"><fgColor indexed="65" /><bgColor indexed="64" '
             '/></patternFill></fill>',
             '<border><left /><right /><top /><bottom style="medium"><color indexed="64" /></bottom><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="solid"><fgColor indexed="65" /><bgColor indexed="64" '
             '/></patternFill></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom '
             'style="medium"><color indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><b /><sz val="36" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme '
             'val="minor" /></font>',
             '<fill><patternFill patternType="solid"><fgColor indexed="65" /><bgColor indexed="64" '
             '/></patternFill></fill>',
             '<border><left /><right /><top /><bottom style="medium"><color indexed="64" /></bottom><diagonal '
             '/></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><b /><sz val="36" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme '
             'val="minor" /></font>',
             '<fill><patternFill patternType="solid"><fgColor indexed="65" /><bgColor indexed="64" '
             '/></patternFill></fill>',
             '<border><left /><right style="medium"><color indexed="64" /></right><top /><bottom '
             'style="medium"><color indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="14" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right /><top /><bottom style="thin"><color '
             'indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="medium"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="medium"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top style="medium"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="medium"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="14" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right /><top style="thin"><color indexed="64" '
             '/></top><bottom style="thin"><color indexed="64" /></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '0'),
            ('<font><sz val="20" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="18" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="20" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="thin"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="11" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="medium"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="medium"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="thin"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="medium"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49'),
            ('<font><sz val="16" /><color theme="1" /><name val="Calibri" /><family val="2" /><scheme val="minor" '
             '/></font>',
             '<fill><patternFill patternType="none" /></fill>',
             '<border><left style="thin"><color indexed="64" /></left><right style="medium"><color indexed="64" '
             '/></right><top style="thin"><color indexed="64" /></top><bottom style="medium"><color indexed="64" '
             '/></bottom><diagonal /></border>',
             {'horizontal': 'center', 'vertical': 'center', 'wrapText': '1'}, '49')]}

BI_DRAWING = ['<xdr:twoCellAnchor><xdr:from><xdr:col>9</xdr:col><xdr:colOff>341586</xdr:colOff><xdr:row>17</xdr:row><xdr:rowOff>116158</xdr:rowOff></xdr:from><xdr:to><xdr:col>9</xdr:col><xdr:colOff>341586</xdr:colOff><xdr:row>18</xdr:row><xdr:rowOff>85397</xdr:rowOff></xdr:to><xdr:cxnSp '
 'macro=""><xdr:nvCxnSpPr><xdr:cNvPr id="2" name="Connecteur droit 1"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{6C3C447C-F14C-400C-931F-49C2D99D432C}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvCxnSpPr/></xdr:nvCxnSpPr><xdr:spPr><a:xfrm><a:off '
 'x="7199586" y="3497533"/><a:ext cx="0" cy="159739"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln '
 'w="19050"><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="1"><a:schemeClr '
 'val="accent1"/></a:lnRef><a:fillRef idx="0"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="tx1"/></a:fontRef></xdr:style></xdr:cxnSp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>9</xdr:col><xdr:colOff>249620</xdr:colOff><xdr:row>18</xdr:row><xdr:rowOff>32845</xdr:rowOff></xdr:from><xdr:to><xdr:col>9</xdr:col><xdr:colOff>433551</xdr:colOff><xdr:row>18</xdr:row><xdr:rowOff>124810</xdr:rowOff></xdr:to><xdr:cxnSp '
 'macro=""><xdr:nvCxnSpPr><xdr:cNvPr id="3" name="Connecteur droit 2"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{B830599B-BA96-40F2-B37C-F84C4ED1B42A}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvCxnSpPr/></xdr:nvCxnSpPr><xdr:spPr><a:xfrm '
 'flipV="1"><a:off x="7107620" y="3604720"/><a:ext cx="183931" cy="91965"/></a:xfrm><a:prstGeom '
 'prst="line"><a:avLst/></a:prstGeom><a:ln w="19050"><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="1"><a:schemeClr '
 'val="accent1"/></a:lnRef><a:fillRef idx="0"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="tx1"/></a:fontRef></xdr:style></xdr:cxnSp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>2</xdr:col><xdr:colOff>454715</xdr:colOff><xdr:row>11</xdr:row><xdr:rowOff>112643</xdr:rowOff></xdr:from><xdr:to><xdr:col>10</xdr:col><xdr:colOff>752889</xdr:colOff><xdr:row>11</xdr:row><xdr:rowOff>112643</xdr:rowOff></xdr:to><xdr:cxnSp '
 'macro=""><xdr:nvCxnSpPr><xdr:cNvPr id="4" name="Connecteur droit 3"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{99C7D66C-BEA6-42DA-9231-505FCFE82B1D}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvCxnSpPr/></xdr:nvCxnSpPr><xdr:spPr><a:xfrm><a:off '
 'x="1978715" y="2351018"/><a:ext cx="6394174" cy="0"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln '
 'w="76200"><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="1"><a:schemeClr '
 'val="accent1"/></a:lnRef><a:fillRef idx="0"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="tx1"/></a:fontRef></xdr:style></xdr:cxnSp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>2</xdr:col><xdr:colOff>460514</xdr:colOff><xdr:row>5</xdr:row><xdr:rowOff>55493</xdr:rowOff></xdr:from><xdr:to><xdr:col>2</xdr:col><xdr:colOff>468795</xdr:colOff><xdr:row>8</xdr:row><xdr:rowOff>186773</xdr:rowOff></xdr:to><xdr:cxnSp '
 'macro=""><xdr:nvCxnSpPr><xdr:cNvPr id="5" name="Connecteur droit 4"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{07307A4D-69A4-4EC7-A300-FBCBA01BA5C4}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvCxnSpPr><a:cxnSpLocks/></xdr:cNvCxnSpPr></xdr:nvCxnSpPr><xdr:spPr><a:xfrm '
 'flipV="1"><a:off x="1984514" y="1131818"/><a:ext cx="8281" cy="712305"/></a:xfrm><a:prstGeom '
 'prst="line"><a:avLst/></a:prstGeom><a:ln w="76200"><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="1"><a:schemeClr '
 'val="accent1"/></a:lnRef><a:fillRef idx="0"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="tx1"/></a:fontRef></xdr:style></xdr:cxnSp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>10</xdr:col><xdr:colOff>653500</xdr:colOff><xdr:row>10</xdr:row><xdr:rowOff>145774</xdr:rowOff></xdr:from><xdr:to><xdr:col>11</xdr:col><xdr:colOff>139978</xdr:colOff><xdr:row>12</xdr:row><xdr:rowOff>62948</xdr:rowOff></xdr:to><xdr:sp '
 'macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="6" name="Ellipse 5"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{6CDED2F8-04F3-40BB-9D17-54EC56DF633D}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvSpPr/></xdr:nvSpPr><xdr:spPr><a:xfrm><a:off '
 'x="8273500" y="2193649"/><a:ext cx="248478" cy="298174"/></a:xfrm><a:prstGeom '
 'prst="ellipse"><a:avLst/></a:prstGeom><a:solidFill><a:schemeClr '
 'val="tx1"/></a:solidFill><a:ln><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="2"><a:schemeClr val="accent1"><a:shade '
 'val="50000"/></a:schemeClr></a:lnRef><a:fillRef idx="1"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="lt1"/></a:fontRef></xdr:style><xdr:txBody><a:bodyPr vertOverflow="clip" horzOverflow="clip" rtlCol="0" '
 'anchor="t"/><a:lstStyle/><a:p><a:pPr algn="l"/><a:endParaRPr lang="fr-FR" '
 'sz="1100"/></a:p></xdr:txBody></xdr:sp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>9</xdr:col><xdr:colOff>341586</xdr:colOff><xdr:row>17</xdr:row><xdr:rowOff>116158</xdr:rowOff></xdr:from><xdr:to><xdr:col>9</xdr:col><xdr:colOff>341586</xdr:colOff><xdr:row>18</xdr:row><xdr:rowOff>85397</xdr:rowOff></xdr:to><xdr:cxnSp '
 'macro=""><xdr:nvCxnSpPr><xdr:cNvPr id="7" name="Connecteur droit 6"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{020EF83E-B47B-4108-B174-95F43E9FD4CC}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvCxnSpPr/></xdr:nvCxnSpPr><xdr:spPr><a:xfrm><a:off '
 'x="7199586" y="3497533"/><a:ext cx="0" cy="159739"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln '
 'w="19050"><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="1"><a:schemeClr '
 'val="accent1"/></a:lnRef><a:fillRef idx="0"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="tx1"/></a:fontRef></xdr:style></xdr:cxnSp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>9</xdr:col><xdr:colOff>249620</xdr:colOff><xdr:row>18</xdr:row><xdr:rowOff>32845</xdr:rowOff></xdr:from><xdr:to><xdr:col>9</xdr:col><xdr:colOff>433551</xdr:colOff><xdr:row>18</xdr:row><xdr:rowOff>124810</xdr:rowOff></xdr:to><xdr:cxnSp '
 'macro=""><xdr:nvCxnSpPr><xdr:cNvPr id="8" name="Connecteur droit 7"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{AFB8651F-476F-4355-8A03-05CD30C11637}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvCxnSpPr/></xdr:nvCxnSpPr><xdr:spPr><a:xfrm '
 'flipV="1"><a:off x="7107620" y="3604720"/><a:ext cx="183931" cy="91965"/></a:xfrm><a:prstGeom '
 'prst="line"><a:avLst/></a:prstGeom><a:ln w="19050"><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="1"><a:schemeClr '
 'val="accent1"/></a:lnRef><a:fillRef idx="0"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="tx1"/></a:fontRef></xdr:style></xdr:cxnSp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>2</xdr:col><xdr:colOff>454715</xdr:colOff><xdr:row>5</xdr:row><xdr:rowOff>93593</xdr:rowOff></xdr:from><xdr:to><xdr:col>10</xdr:col><xdr:colOff>752889</xdr:colOff><xdr:row>5</xdr:row><xdr:rowOff>93593</xdr:rowOff></xdr:to><xdr:cxnSp '
 'macro=""><xdr:nvCxnSpPr><xdr:cNvPr id="9" name="Connecteur droit 8"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{7F6D9D58-6FF9-424E-8D3C-0731D76D54B7}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvCxnSpPr/></xdr:nvCxnSpPr><xdr:spPr><a:xfrm><a:off '
 'x="1978715" y="1169918"/><a:ext cx="6394174" cy="0"/></a:xfrm><a:prstGeom prst="line"><a:avLst/></a:prstGeom><a:ln '
 'w="76200"><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="1"><a:schemeClr '
 'val="accent1"/></a:lnRef><a:fillRef idx="0"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="tx1"/></a:fontRef></xdr:style></xdr:cxnSp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>2</xdr:col><xdr:colOff>269600</xdr:colOff><xdr:row>7</xdr:row><xdr:rowOff>117200</xdr:rowOff></xdr:from><xdr:to><xdr:col>2</xdr:col><xdr:colOff>628650</xdr:colOff><xdr:row>9</xdr:row><xdr:rowOff>34373</xdr:rowOff></xdr:to><xdr:sp '
 'macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="10" name="Ellipse 9"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{29AF129D-D311-49BA-8ABD-763B2BF1CE3C}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvSpPr/></xdr:nvSpPr><xdr:spPr><a:xfrm><a:off '
 'x="1793600" y="1584050"/><a:ext cx="359050" cy="298173"/></a:xfrm><a:prstGeom '
 'prst="ellipse"><a:avLst/></a:prstGeom><a:solidFill><a:schemeClr '
 'val="tx1"/></a:solidFill><a:ln><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="2"><a:schemeClr val="accent1"><a:shade '
 'val="50000"/></a:schemeClr></a:lnRef><a:fillRef idx="1"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="lt1"/></a:fontRef></xdr:style><xdr:txBody><a:bodyPr vertOverflow="clip" horzOverflow="clip" rtlCol="0" '
 'anchor="t"/><a:lstStyle/><a:p><a:pPr algn="l"/><a:endParaRPr lang="fr-FR" '
 'sz="1100"/></a:p></xdr:txBody></xdr:sp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>10</xdr:col><xdr:colOff>590550</xdr:colOff><xdr:row>4</xdr:row><xdr:rowOff>126724</xdr:rowOff></xdr:from><xdr:to><xdr:col>11</xdr:col><xdr:colOff>178078</xdr:colOff><xdr:row>6</xdr:row><xdr:rowOff>34373</xdr:rowOff></xdr:to><xdr:sp '
 'macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="11" name="Ellipse 10"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{B1F576FF-104A-47E9-A1AD-3DE9360F2975}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvSpPr/></xdr:nvSpPr><xdr:spPr><a:xfrm><a:off '
 'x="8210550" y="1012549"/><a:ext cx="349528" cy="298174"/></a:xfrm><a:prstGeom '
 'prst="ellipse"><a:avLst/></a:prstGeom><a:solidFill><a:schemeClr '
 'val="tx1"/></a:solidFill><a:ln><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="2"><a:schemeClr val="accent1"><a:shade '
 'val="50000"/></a:schemeClr></a:lnRef><a:fillRef idx="1"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="lt1"/></a:fontRef></xdr:style><xdr:txBody><a:bodyPr vertOverflow="clip" horzOverflow="clip" rtlCol="0" '
 'anchor="t"/><a:lstStyle/><a:p><a:pPr algn="l"/><a:endParaRPr lang="fr-FR" '
 'sz="1100"/></a:p></xdr:txBody></xdr:sp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>2</xdr:col><xdr:colOff>271671</xdr:colOff><xdr:row>10</xdr:row><xdr:rowOff>140806</xdr:rowOff></xdr:from><xdr:to><xdr:col>2</xdr:col><xdr:colOff>652671</xdr:colOff><xdr:row>12</xdr:row><xdr:rowOff>57979</xdr:rowOff></xdr:to><xdr:sp '
 'macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="12" name="Ellipse 11"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{A99E7A02-BF5D-4474-BA38-BB6D5A52D12F}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvSpPr/></xdr:nvSpPr><xdr:spPr><a:xfrm><a:off '
 'x="1795671" y="2188681"/><a:ext cx="381000" cy="298173"/></a:xfrm><a:prstGeom '
 'prst="ellipse"><a:avLst/></a:prstGeom><a:solidFill><a:schemeClr '
 'val="tx1"/></a:solidFill><a:ln><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="2"><a:schemeClr val="accent1"><a:shade '
 'val="50000"/></a:schemeClr></a:lnRef><a:fillRef idx="1"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="lt1"/></a:fontRef></xdr:style><xdr:txBody><a:bodyPr vertOverflow="clip" horzOverflow="clip" rtlCol="0" '
 'anchor="t"/><a:lstStyle/><a:p><a:pPr algn="l"/><a:endParaRPr lang="fr-FR" '
 'sz="1100"/></a:p></xdr:txBody></xdr:sp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>6</xdr:col><xdr:colOff>371891</xdr:colOff><xdr:row>10</xdr:row><xdr:rowOff>138321</xdr:rowOff></xdr:from><xdr:to><xdr:col>6</xdr:col><xdr:colOff>752891</xdr:colOff><xdr:row>12</xdr:row><xdr:rowOff>55494</xdr:rowOff></xdr:to><xdr:sp '
 'macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="13" name="Ellipse 12"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{AAC01C9E-6856-45DD-AA89-7F306BFAB48D}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvSpPr/></xdr:nvSpPr><xdr:spPr><a:xfrm><a:off '
 'x="4943891" y="2186196"/><a:ext cx="381000" cy="298173"/></a:xfrm><a:prstGeom '
 'prst="ellipse"><a:avLst/></a:prstGeom><a:solidFill><a:schemeClr '
 'val="tx1"/></a:solidFill><a:ln><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="2"><a:schemeClr val="accent1"><a:shade '
 'val="50000"/></a:schemeClr></a:lnRef><a:fillRef idx="1"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="lt1"/></a:fontRef></xdr:style><xdr:txBody><a:bodyPr vertOverflow="clip" horzOverflow="clip" rtlCol="0" '
 'anchor="t"/><a:lstStyle/><a:p><a:pPr algn="l"/><a:endParaRPr lang="fr-FR" '
 'sz="1100"/></a:p></xdr:txBody></xdr:sp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>17</xdr:col><xdr:colOff>9525</xdr:colOff><xdr:row>5</xdr:row><xdr:rowOff>100634</xdr:rowOff></xdr:from><xdr:to><xdr:col>19</xdr:col><xdr:colOff>738394</xdr:colOff><xdr:row>5</xdr:row><xdr:rowOff>100634</xdr:rowOff></xdr:to><xdr:cxnSp '
 'macro=""><xdr:nvCxnSpPr><xdr:cNvPr id="14" name="Connecteur droit 13"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{BDF22BBE-FC55-469B-97BD-858C74730AC5}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvCxnSpPr/></xdr:nvCxnSpPr><xdr:spPr><a:xfrm><a:off '
 'x="12963525" y="1176959"/><a:ext cx="2252869" cy="0"/></a:xfrm><a:prstGeom '
 'prst="line"><a:avLst/></a:prstGeom><a:ln w="76200"><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="1"><a:schemeClr '
 'val="accent1"/></a:lnRef><a:fillRef idx="0"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="tx1"/></a:fontRef></xdr:style></xdr:cxnSp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>2</xdr:col><xdr:colOff>460514</xdr:colOff><xdr:row>8</xdr:row><xdr:rowOff>84068</xdr:rowOff></xdr:from><xdr:to><xdr:col>2</xdr:col><xdr:colOff>468795</xdr:colOff><xdr:row>12</xdr:row><xdr:rowOff>24848</xdr:rowOff></xdr:to><xdr:cxnSp '
 'macro=""><xdr:nvCxnSpPr><xdr:cNvPr id="15" name="Connecteur droit 14"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{E850B247-9EC1-4093-9596-36F3DA6CF63A}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvCxnSpPr><a:cxnSpLocks/></xdr:cNvCxnSpPr></xdr:nvCxnSpPr><xdr:spPr><a:xfrm '
 'flipV="1"><a:off x="1984514" y="1741418"/><a:ext cx="8281" cy="712305"/></a:xfrm><a:prstGeom '
 'prst="line"><a:avLst/></a:prstGeom><a:ln w="76200"><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="1"><a:schemeClr '
 'val="accent1"/></a:lnRef><a:fillRef idx="0"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="tx1"/></a:fontRef></xdr:style></xdr:cxnSp><xdr:clientData/></xdr:twoCellAnchor>',
 '<xdr:twoCellAnchor><xdr:from><xdr:col>6</xdr:col><xdr:colOff>429041</xdr:colOff><xdr:row>4</xdr:row><xdr:rowOff>138321</xdr:rowOff></xdr:from><xdr:to><xdr:col>7</xdr:col><xdr:colOff>48041</xdr:colOff><xdr:row>6</xdr:row><xdr:rowOff>45969</xdr:rowOff></xdr:to><xdr:sp '
 'macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="16" name="Ellipse 15"><a:extLst><a:ext '
 'uri="{FF2B5EF4-FFF2-40B4-BE49-F238E27FC236}"><a16:creationId '
 'xmlns:a16="http://schemas.microsoft.com/office/drawing/2014/main" '
 'id="{A249CD80-2041-07E2-9499-57C9BCC531BB}"/></a:ext></a:extLst></xdr:cNvPr><xdr:cNvSpPr/></xdr:nvSpPr><xdr:spPr><a:xfrm><a:off '
 'x="5001041" y="1024146"/><a:ext cx="381000" cy="298173"/></a:xfrm><a:prstGeom '
 'prst="ellipse"><a:avLst/></a:prstGeom><a:solidFill><a:schemeClr '
 'val="tx1"/></a:solidFill><a:ln><a:solidFill><a:sysClr val="windowText" '
 'lastClr="000000"/></a:solidFill></a:ln></xdr:spPr><xdr:style><a:lnRef idx="2"><a:schemeClr val="accent1"><a:shade '
 'val="50000"/></a:schemeClr></a:lnRef><a:fillRef idx="1"><a:schemeClr val="accent1"/></a:fillRef><a:effectRef '
 'idx="0"><a:schemeClr val="accent1"/></a:effectRef><a:fontRef idx="minor"><a:schemeClr '
 'val="lt1"/></a:fontRef></xdr:style><xdr:txBody><a:bodyPr vertOverflow="clip" horzOverflow="clip" rtlCol="0" '
 'anchor="t"/><a:lstStyle/><a:p><a:pPr algn="l"/><a:endParaRPr lang="fr-FR" '
 'sz="1100"/></a:p></xdr:txBody></xdr:sp><xdr:clientData/></xdr:twoCellAnchor>']


# Largeur des caractères de Calibri (métriques identiques à Carlito), en millièmes de la taille de police : sert à
# réduire la police d'un nom qui dépasserait de sa case.
CALIBRI_WIDTHS = {' ': 226,
 '!': 326,
 '"': 401,
 '#': 498,
 '$': 507,
 '%': 715,
 '&': 682,
 "'": 221,
 '(': 303,
 ')': 303,
 '*': 498,
 '+': 498,
 ',': 250,
 '-': 306,
 '.': 252,
 '/': 386,
 '0': 507,
 '1': 507,
 '2': 507,
 '3': 507,
 '4': 507,
 '5': 507,
 '6': 507,
 '7': 507,
 '8': 507,
 '9': 507,
 ':': 268,
 ';': 268,
 '<': 498,
 '=': 498,
 '>': 498,
 '?': 463,
 '@': 894,
 'A': 579,
 'B': 544,
 'C': 533,
 'D': 615,
 'E': 488,
 'F': 459,
 'G': 631,
 'H': 623,
 'I': 252,
 'J': 319,
 'K': 520,
 'L': 420,
 'M': 855,
 'N': 646,
 'O': 662,
 'P': 517,
 'Q': 673,
 'R': 543,
 'S': 459,
 'T': 487,
 'U': 642,
 'V': 567,
 'W': 890,
 'X': 519,
 'Y': 487,
 'Z': 468,
 '[': 307,
 '\\': 386,
 ']': 307,
 '^': 498,
 '_': 498,
 '`': 291,
 'a': 479,
 'b': 525,
 'c': 423,
 'd': 525,
 'e': 498,
 'f': 305,
 'g': 471,
 'h': 525,
 'i': 229,
 'j': 239,
 'k': 455,
 'l': 229,
 'm': 799,
 'n': 525,
 'o': 527,
 'p': 525,
 'q': 525,
 'r': 349,
 's': 391,
 't': 335,
 'u': 525,
 'v': 452,
 'w': 715,
 'x': 433,
 'y': 453,
 'z': 395,
 '{': 314,
 '|': 460,
 '}': 314,
 '~': 498,
 '°': 339,
 '²': 336,
 '³': 334,
 'µ': 550,
 '·': 252,
 'À': 579,
 'Â': 579,
 'Ä': 579,
 'Ç': 533,
 'È': 488,
 'É': 488,
 'Ê': 488,
 'Ë': 488,
 'Î': 252,
 'Ï': 252,
 'Ô': 662,
 'Ö': 662,
 'Ù': 642,
 'Û': 642,
 'Ü': 642,
 'à': 479,
 'â': 479,
 'ä': 479,
 'ç': 423,
 'è': 498,
 'é': 498,
 'ê': 498,
 'ë': 498,
 'î': 229,
 'ï': 229,
 'ô': 527,
 'ö': 527,
 'ù': 525,
 'û': 525,
 'ü': 525,
 'ÿ': 453,
 '€': 507}
