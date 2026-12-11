"""Each source module has fetch(cfg) -> list of job dicts with these keys:
source, company, title, location, link, posted, stipend (free text), and optionally
salary_min / salary_max / salary_unit (numbers + 'month'/'year'), is_intern (bool),
estimate (bool, stipend is the site's estimate), desc (short description).
"""
ALL = ["hirehire", "interndoor", "clera", "yc", "astra", "unstop", "startup_maps", "ats", "linkedin"]
