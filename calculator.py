class MarginCalculator:
    """Класс для расчета маржи по различным формулам"""
    
    @staticmethod
    def calculate_margin_percentage(price, discount_percent, salary_type, salary_value, 
                                  implant_price, acquiring_percent, curator_percent=0):
        """
        Расчет маржи в процентах
        
        Args:
            price (float): Цена услуги
            discount_percent (float): Процент скидки
            salary_type (str): Тип зарплаты ('fixed', 'percentage', 'percentage_minus_consumables')
            salary_value (float): Значение зарплаты
            implant_price (float): Цена имплантата
            acquiring_percent (float): Процент эквайринга
            curator_percent (float): Процент куратора (по умолчанию 0)
        
        Returns:
            float: Маржа в процентах
        """
        # Базовая цена с учетом скидки
        discounted_price = price * (1 - discount_percent / 100)
        
        # Расчет зарплаты врача
        if salary_type == "fixed":
            doctor_salary = salary_value * 1.15
        elif salary_type == "percentage":
            doctor_salary = (salary_value / 100) * price * 1.15
        elif salary_type == "percentage_minus_consumables":
            doctor_salary = (salary_value / 100) * (price - implant_price) * 1.15
        else:
            raise ValueError("Неизвестный тип зарплаты")
        
        # Расчет эквайринга
        acquiring_cost = (acquiring_percent / 100) * price
        
        # Расчет комиссии куратора
        curator_cost = (curator_percent / 100) * price * 1.15
        
        # Фиксированные расходы
        fixed_costs = 3200
        
        # Расчет маржи
        margin = discounted_price - doctor_salary - implant_price - fixed_costs - acquiring_cost - curator_cost
        
        # Маржа в процентах
        margin_percentage = (margin / price) * 100
        
        return margin_percentage
    
    @staticmethod
    def calculate_margin_rubles(price, discount_percent, salary_type, salary_value, 
                               implant_price, acquiring_percent, curator_percent=0):
        """
        Расчет маржи в рублях
        
        Returns:
            float: Маржа в рублях
        """
        # Базовая цена с учетом скидки
        discounted_price = price * (1 - discount_percent / 100)
        
        # Расчет зарплаты врача
        if salary_type == "fixed":
            doctor_salary = salary_value * 1.15
        elif salary_type == "percentage":
            doctor_salary = (salary_value / 100) * price * 1.15
        elif salary_type == "percentage_minus_consumables":
            doctor_salary = (salary_value / 100) * (price - implant_price) * 1.15
        else:
            raise ValueError("Неизвестный тип зарплаты")
        
        # Расчет эквайринга
        acquiring_cost = (acquiring_percent / 100) * price
        
        # Расчет комиссии куратора
        curator_cost = (curator_percent / 100) * price * 1.15
        
        # Фиксированные расходы
        fixed_costs = 3200
        
        # Расчет маржи
        margin = discounted_price - doctor_salary - implant_price - fixed_costs - acquiring_cost - curator_cost
        
        return margin
    
    @staticmethod
    def format_result(price, discount_percent, salary_type, salary_value, 
                     implant_price, acquiring_percent, curator_percent=0):
        """
        Форматирование результата расчета с обработкой ошибок
        
        Returns:
            str: Отформатированный результат
        """
        try:
            # Проверка входных данных
            if not all(isinstance(x, (int, float)) for x in [price, discount_percent, salary_value, implant_price, acquiring_percent]):
                raise ValueError("Все числовые значения должны быть числами")
            
            if price <= 0:
                raise ValueError("Цена должна быть больше нуля")
            
            margin_percentage = MarginCalculator.calculate_margin_percentage(
                price, discount_percent, salary_type, salary_value, 
                implant_price, acquiring_percent, curator_percent
            )
            
            margin_rubles = MarginCalculator.calculate_margin_rubles(
                price, discount_percent, salary_type, salary_value, 
                implant_price, acquiring_percent, curator_percent
            )
        except Exception as e:
            return f"❌ **Ошибка расчета:** {str(e)}\n\nПроверьте введенные данные и попробуйте снова."
        
        # Определение эмодзи для маржи
        if margin_percentage > 0:
            emoji = "🟢"
            status = "ПОЛОЖИТЕЛЬНАЯ"
        else:
            emoji = "🔴"
            status = "ОТРИЦАТЕЛЬНАЯ"
        
        result = f"""☑️ РЕЗУЛЬТАТ РАСЧЕТА МАРЖИ 

▫️{status}
▫️ В рублях: {margin_rubles:,.0f} ₽
▫️ В процентах: {margin_percentage:.1f}%"""
        
        return result
