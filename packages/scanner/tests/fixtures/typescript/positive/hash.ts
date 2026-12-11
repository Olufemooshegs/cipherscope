import { createHash } from 'crypto';

const h: string = createHash('md5').update('x').digest('hex');
