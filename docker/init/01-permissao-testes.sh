#!/bin/bash
# o python manage.py test cria um banco test_<nome>, entao o usuario
# da aplicacao precisa de permissao nele (sem usar o root)
mysql -uroot -p"$MYSQL_ROOT_PASSWORD" <<SQL
GRANT ALL PRIVILEGES ON \`test_${MYSQL_DATABASE}\`.* TO '${MYSQL_USER}'@'%';
FLUSH PRIVILEGES;
SQL
