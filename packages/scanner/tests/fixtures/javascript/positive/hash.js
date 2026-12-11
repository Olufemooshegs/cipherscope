const crypto = require('crypto');
const CryptoJS = require('crypto-js');

crypto.createHash('md5').update('x').digest('hex');
crypto.createHash('sha1').update('x').digest('hex');
crypto.createHash('sha256').update('x').digest('hex');
crypto.createHash('sha512').update('x').digest('hex');

CryptoJS.MD5('x').toString();
CryptoJS.SHA1('x').toString();
CryptoJS.SHA256('x').toString();
