import * as jwt from 'jsonwebtoken';

interface Payload {
  sub: string;
}

const payload: Payload = { sub: '1' };
const token = jwt.sign(payload, 'secret', { algorithm: 'RS256' });
