import * as jwt from 'jsonwebtoken';
import { createHash } from 'crypto';

const token = jwt.sign({ sub: '1' }, 'secret', { algorithm: 'RS256' });
const digest = createHash('sha256').update('x').digest('hex');
