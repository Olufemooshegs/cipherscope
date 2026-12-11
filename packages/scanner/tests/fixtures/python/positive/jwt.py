"""Positive: PyJWT signing with various algorithms."""
import jwt

token1 = jwt.encode({'sub': '1'}, 'secret', algorithm='RS256')
token2 = jwt.encode({'sub': '1'}, 'secret', algorithm='ES256')
token3 = jwt.encode({'sub': '1'}, 'secret', algorithm='HS256')
