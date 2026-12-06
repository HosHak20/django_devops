pipeline{
    agent any
    
    stages{
        stage("Setup"){
            steps{
                sh"""
                python3 -m venv .venv
                . .venv/bin/activate
                pip install -r requirements.txt
                """
            }
        }
        stage("Make test db"){
            steps{
                sh"""
                . .venv/bin/activate
                python manage.py migrate
                """
            }
        }
        stage("Tests"){
            steps{
                sh"""
                . .venv/bin/activate
                pytest
                """
            }
            post{
                always{
                    sh 'rm -f *.sqlite3'
                }
            }
        }
        
    }
}