# CSP Customer Manager

A professional Windows desktop application for managing Customer Service Point (CSP) operations with secure single-user authentication.

## 🚀 Features

- **🔐 Secure Authentication**: Single-user login system with encrypted password storage
- **👥 Customer Management**: Register and manage customer information
- **📞 Visit Logging**: Track customer visits and interactions
- **🔍 Search & Actions**: Quick search and customer actions (call, WhatsApp)
- **📊 Reports & Export**: Export customer data to CSV format
- **💾 Automatic Backup**: Daily automatic database backups
- **🎨 Modern UI**: Clean, professional interface design

## 📋 Requirements

- Windows 10/11
- Python 3.8+ (for development)
- PyInstaller (for building executable)

## 🛠️ Installation

### For End Users (Windows)
1. Download `CSPAppFinal.exe` from the releases
2. Run the executable
3. First time: Create your account (User ID & Password)
4. Login and start managing customers

### For Developers
```bash
# Clone the repository
git clone https://github.com/yourusername/csp-customer-manager.git
cd csp-customer-manager

# Install dependencies
pip install -r requirements.txt

# Run the application
python main.py

# Build executable
pyinstaller --onefile --noconsole --name "CSPAppFinal" main.py
```

## 🔐 Authentication System

- **First Time**: Setup account with User ID and Password
- **Credentials**: Stored securely in `data/user_credentials.json`
- **Login**: Required for each session
- **Logout**: Available from the main interface

## 📁 Project Structure

```
CSP-Customer-Manager/
├── main.py                    # Main application code
├── requirements.txt           # Python dependencies
├── build.bat                 # Build script for Windows
├── cleanup.bat               # Cleanup script
├── README.md                 # This file
├── .gitignore               # Git ignore rules
└── dist/
    └── CSPAppFinal.exe      # Final executable
```

## 🎯 Usage

### Customer Registration
- Navigate to "Register Customer" tab
- Fill in customer details (Name, Phone, Aadhaar, etc.)
- Save customer information

### Visit Logging
- Go to "Log Visit / Quick Call" tab
- Search customer by phone/account/Aadhaar
- Log visit purpose and time
- Quick call/WhatsApp integration

### Search & Actions
- Use "Search & Actions" tab
- Search customers by name, phone, or account
- Perform quick actions (call, WhatsApp, edit)

### Reports & Backup
- Export customer data to CSV
- Manual backup creation
- Automatic daily backups

## 🔧 Configuration

The application creates the following directories automatically:
- `data/` - Database and credentials storage
- `backup/` - Daily backup files

## 🚨 Security Notes

- User credentials are stored locally in encrypted format
- Database files are stored locally
- No internet connection required
- Suitable for offline use

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📞 Support

For support and questions, please open an issue on GitHub.

## 🎉 Acknowledgments

- Built with Python and Tkinter
- Uses SQLite for data storage
- PyInstaller for executable creation
