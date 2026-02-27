#  Copyright (c) 2025 IQ7amo
#  Licensed under the GNU AGPL v3.0: https://www.gnu.org/licenses/agpl-3.0.html
#  Part of the TgMaker project. All rights reserved where applicable.


class Error:
    """Error response model"""
    def __init__(self, message: str, code: int | None = None):
        self.message = message
        self.code = code
    
    def __repr__(self):
        return f"Error(message='{self.message}', code={self.code})"
    
    def __str__(self):
        return self.message
