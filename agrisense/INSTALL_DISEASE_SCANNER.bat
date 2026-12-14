@echo off
cd /d "%~dp0"
echo Installing the leaf-disease scanner (TensorFlow)...
pip install -r requirements-disease.txt
if errorlevel 1 (
    echo.
    echo Install failed. If you see a path-length error mentioning tensorflow,
    echo see README section 3 "Windows install notes" for the fix.
    pause
    exit /b 1
)
echo Generating demo training images...
python ml\generate_leaf_data.py
echo Training the CNN (a few minutes)...
python ml\train_disease_model.py
echo.
echo Done. Restart the app with RUN_APP.bat and open the Leaf Scanner page.
pause
