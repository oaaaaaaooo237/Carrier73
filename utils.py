from datetime import date, timedelta
from chinese_calendar import is_workday, is_holiday, get_holiday_detail
from lunarcalendar import Converter, Solar
import logging

class CalendarHelper:
    @staticmethod
    def get_lunar_date_string(solar_date: date) -> str:
        """Convert solar date to lunar date string (e.g. '初一', '正月', '十五') or Solar Term."""
        try:
            solar = Solar(solar_date.year, solar_date.month, solar_date.day)
            lunar = Converter.Solar2Lunar(solar)
            
            if hasattr(lunar, 'term') and lunar.term:
                return lunar.term
            
            chinese_months = ['正月', '二月', '三月', '四月', '五月', '六月', 
                              '七月', '八月', '九月', '十月', '冬月', '腊月']
            chinese_days = ['初一', '初二', '初三', '初四', '初五', '初六', '初七', '初八', '初九', '初十',
                            '十一', '十二', '十三', '十四', '十五', '十六', '十七', '十八', '十九', '二十',
                            '廿一', '廿二', '廿三', '廿四', '廿五', '廿六', '廿七', '廿八', '廿九', '三十']
            
            if lunar.day == 1:
                return chinese_months[lunar.month - 1]
            return chinese_days[lunar.day - 1]
        except Exception as e:
            # logging.error(f"Error converting lunar date: {e}")
            return ""

    @staticmethod
    def get_holiday_status(day: date):
        """
        Returns: 
        - '休' (Rest) for statutory holidays or special off-days.
        - '班' (Work) for make-up workdays on weekends.
        - None for regular days.
        """
        try:
            # Try to get holiday detail from chinese_calendar
            on_holiday, holiday_name = get_holiday_detail(day)
            
            if on_holiday:
                if holiday_name:
                    return "休"
            else:
                if day.weekday() >= 5: # 5=Sat, 6=Sun
                    return "班"
        except NotImplementedError:
            # Fallback for future years not supported by library yet
            # Just standard weekend logic
            if day.weekday() >= 5:
                return None # Standard weekend, don't mark as '班' or '休' specifically unless we want to mark all weekends?
                # v1.2.1 didn't mark normal weekends. '班' is for make-up workdays.
                # So if we don't know, we assume it's a normal day/weekend.
                pass
        except Exception as e:
            logging.error(f"Error getting holiday status: {e}")
            
        return None

    @staticmethod
    def get_week_range(day: date):
        """Return start (Mon) and end (Sun) of the week for the given day."""
        start = day - timedelta(days=day.weekday())
        end = start + timedelta(days=6)
        return start, end
