const crypto = require('crypto');

crypto.createCipheriv('aes-256-gcm', key, iv);
crypto.createCipheriv('aes-128-cbc', key, iv);
crypto.createDecipheriv('aes-256-gcm', key, iv);
