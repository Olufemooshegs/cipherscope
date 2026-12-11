const jwt = require('jsonwebtoken');

jwt.sign({ sub: '1' }, 'secret', { algorithm: 'RS256' });
jwt.sign({ sub: '1' }, 'secret', { algorithm: 'ES256' });
jwt.sign({ sub: '1' }, 'secret', { algorithm: 'HS256' });
jwt.verify(token, 'secret', { algorithms: ['RS256'] });
